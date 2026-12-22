"""Step-2 account and input-token checks (D-039). Free endpoints only; never sends a Messages request.

  AUDIT_ALLOW_API=1 python -m audit.checks probe     GET /v1/messages/batches?limit=1 (read-only, D-048)
  AUDIT_ALLOW_API=1 python -m audit.checks account   GET /v1/models/{id} for the three models
  AUDIT_ALLOW_API=1 python -m audit.checks tokens    POST /v1/messages/count_tokens for every request shape

Output goes to runs/checks/. Keys are never printed.
"""
import json
import sys
import time
from datetime import datetime, timezone

from . import config as C
from . import plan
from .credentials import make_client

OUT = C.ROOT / "runs" / "checks"


def _now():
    return datetime.now(timezone.utc).isoformat()


def probe(client):
    """Read-only: list at most one batch. Processes no tokens; shows whether the sign-in can reach batch endpoints."""
    try:
        page = client.messages.batches.list(limit=1)
        return {"ok": True, "status": 200, "n_listed": len(page.data), "checked_at": _now()}
    except Exception as e:
        return {"ok": False, "status": getattr(e, "status_code", None), "error_type": type(e).__name__,
                "message": str(e)[:500], "checked_at": _now()}


def account(client):
    rows = []
    for model in C.MODELS:
        try:
            m = client.models.retrieve(model)
            rows.append({"model": model, "ok": True, "id": m.id, "display_name": m.display_name,
                         "created_at": str(m.created_at), "checked_at": _now()})
        except Exception as e:  # SDK errors carry status and message, never the key
            rows.append({"model": model, "ok": False, "error_type": type(e).__name__,
                         "status": getattr(e, "status_code", None), "message": str(e)[:500], "checked_at": _now()})
    return rows


def counted_shapes():
    """(model, prompt text) -> input_tokens, from every count_tokens file already saved."""
    meta = {r["custom_id"]: r for b in C.BATCH_ORDER for r in plan.build(b)}
    out = {}
    for f in sorted(OUT.glob("count_tokens*.jsonl")):
        for line in open(f):
            r = json.loads(line)
            req = meta.get(r["custom_id"])
            if req:
                out[(req["params"]["model"], req["params"]["messages"][0]["content"])] = r["input_tokens"]
    return out


def tokens(client):
    seen, rows = set(counted_shapes()), []  # only shapes not counted before (amendment 1, D-055)
    for b in C.BATCH_ORDER:
        for r in plan.build(b):
            p = r["params"]
            key = (p["model"], p["messages"][0]["content"])
            if key in seen:
                continue
            seen.add(key)
            bound = plan.input_token_bound(r)
            res = client.messages.count_tokens(model=p["model"], messages=p["messages"],
                                               output_config=p["output_config"])
            rows.append({"model": p["model"], "custom_id": r["custom_id"], "input_tokens": res.input_tokens,
                         "bound": bound, "within_bound": res.input_tokens <= bound})
            time.sleep(0.7)  # stay well under per-minute limits
    return rows


def main(argv=None):
    cmd = (argv or sys.argv[1:] or [""])[0]
    if cmd not in ("probe", "account", "tokens"):
        sys.exit(__doc__)
    client = make_client(max_retries=5)
    OUT.mkdir(parents=True, exist_ok=True)
    if cmd == "probe":
        r = probe(client)
        (OUT / "batch_probe.json").write_text(json.dumps(r, indent=2))
        print("batch list probe:", "200 OK" if r["ok"] else f"FAILED {r['status']} {r['error_type']}: {r['message']}")
        sys.exit(0 if r["ok"] else 1)
    if cmd == "account":
        rows = account(client)
        (OUT / "account.json").write_text(json.dumps(rows, indent=2))
        for r in rows:
            print(r["model"], "OK" if r["ok"] else f"FAILED {r['status']} {r['error_type']}: {r['message']}")
        sys.exit(0 if all(r["ok"] for r in rows) else 1)
    rows = tokens(client)
    name = "count_tokens.jsonl" if not (OUT / "count_tokens.jsonl").exists() else f"count_tokens_{datetime.now(timezone.utc):%Y%m%dT%H%M%S}.jsonl"
    with open(OUT / name, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    over = [r for r in rows if not r["within_bound"]]
    by = {}
    for r in rows:
        by.setdefault(r["model"], []).append(r["input_tokens"] / r["bound"])
    for m, v in by.items():
        print(f"{m}: {len(v)} prompts, max actual/bound {max(v):.3f}, mean {sum(v)/len(v):.3f}")
    print(f"{len(over)} request shapes over the bound" + (": " + ", ".join(r["custom_id"] for r in over) if over else ""))
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
