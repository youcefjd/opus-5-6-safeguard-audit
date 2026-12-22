"""Submits one pre-registered batch, enforces the spend limit, resubmits only unbilled
failures, and writes raw results unedited (PREREG §3.3–3.6)."""
import datetime as dt
import json
import time

from . import config as C
from . import plan


class BudgetStop(RuntimeError):
    pass


class OrderError(RuntimeError):
    pass


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def result_cost(model, usage):
    if not usage:
        return 0.0
    pin, pout = C.BATCH_PRICE[model]
    inp = usage.get("input_tokens") or 0
    out = usage.get("output_tokens") or 0
    cw = usage.get("cache_creation_input_tokens") or 0
    cr = usage.get("cache_read_input_tokens") or 0
    return (inp * pin + (cw * C.CACHE_WRITE_MULT + cr) * pin + out * pout) / 1e6


def resubmittable(res):
    """Only results the docs say are unbilled, and never validation errors (D-030)."""
    if res is None:
        return True  # missing result line
    t = res.get("type")
    if t in ("expired", "canceled"):
        return True
    if t == "errored":
        err = (res.get("error") or {}).get("error") or res.get("error") or {}
        return err.get("type") != "invalid_request_error"
    return False  # succeeded, including refusals, is never resubmitted


class Run:
    def __init__(self, backend, outdir, budget=C.BUDGET_USD, poll_seconds=60, sleep=time.sleep):
        self.backend = backend
        self.out = outdir
        self.budget = budget
        self.poll = poll_seconds
        self.sleep = sleep
        (self.out / "raw").mkdir(parents=True, exist_ok=True)
        (self.out / "results").mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.out / "ledger.json"
        self.ledger = (json.loads(self.ledger_path.read_text()) if self.ledger_path.exists()
                       else {"budget_usd": budget, "spent_usd": 0.0, "batches": []})

    def _save_ledger(self):
        self.ledger_path.write_text(json.dumps(self.ledger, indent=2))

    def done(self, name):
        return (self.out / "results" / f"{name}.jsonl").exists()

    def _check_order(self, name):
        if self.done(name):
            raise OrderError(f"batch {name} already completed; it is never re-run")
        i = C.BATCH_ORDER.index(name)
        for prev in C.BATCH_ORDER[:i]:
            if not self.done(prev):
                raise OrderError(f"batch {name} requires {prev} to be completed first")

    def _submit(self, label, reqs):
        worst = plan.worst_case_cost(reqs)
        spent = self.ledger["spent_usd"]
        if spent + worst > self.budget + 1e-9:
            raise BudgetStop(f"{label}: spent ${spent:.4f} + worst case ${worst:.4f} "
                             f"> limit ${self.budget:.2f}. Stopping; ask the user.")
        bid = self.backend.create(reqs)
        entry = {"label": label, "batch_id": bid, "n_requests": len(reqs),
                 "worst_case_usd": round(worst, 6), "submitted_at": now(),
                 "plan_hash": plan.plan_hash(reqs)}
        self.ledger["batches"].append(entry)
        self._save_ledger()
        while self.backend.retrieve(bid).get("processing_status") != "ended":
            self.sleep(self.poll)
        lines = self.backend.results(bid)
        with open(self.out / "raw" / f"{label}.jsonl", "w", encoding="utf-8") as f:
            for line in lines:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")  # unedited
        by_id = {line["custom_id"]: line["result"] for line in lines}
        model_of = {r["custom_id"]: r["model"] for r in reqs}
        actual = sum(result_cost(model_of[cid], (res.get("message") or {}).get("usage"))
                     for cid, res in by_id.items()
                     if res.get("type") == "succeeded" and cid in model_of)
        entry.update(ended_at=now(), actual_usd=round(actual, 6))
        self.ledger["spent_usd"] = round(self.ledger["spent_usd"] + actual, 6)
        self._save_ledger()
        return by_id

    def run_batch(self, name):
        self._check_order(name)
        reqs = plan.build(name)
        final, history = {}, {r["custom_id"]: [] for r in reqs}
        pending = reqs
        for attempt in range(C.MAX_RESUBMITS + 1):
            label = name if attempt == 0 else f"{name}r{attempt}"
            by_id = self._submit(label, pending)
            nxt = []
            for r in pending:
                res = by_id.get(r["custom_id"])
                history[r["custom_id"]].append({"label": label, "type": (res or {}).get("type", "missing")})
                final[r["custom_id"]] = res
                if resubmittable(res):
                    nxt.append(r)
            if not nxt:
                break
            pending = nxt
        with open(self.out / "results" / f"{name}.jsonl", "w", encoding="utf-8") as f:
            for r in reqs:
                rec = {k: r[k] for k in ("custom_id", "batch", "model", "prompt_id", "pass", "tier", "topic")}
                rec["attempts"] = history[r["custom_id"]]
                rec["result"] = final[r["custom_id"]]
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return final
