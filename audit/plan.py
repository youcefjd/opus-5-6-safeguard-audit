"""Builds the batch request lists from the frozen prompt files (PREREG §3)."""
import hashlib
import json
import random
import re

from . import config as C

CUSTOM_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def load_prompts(which):
    path = C.PROMPTS_FILE if which == "main" else C.SMOKE_FILE
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    for r in rows:  # refuse to run on prompts that don't match their recorded hash
        if hashlib.sha256(r["prompt"].encode("utf-8")).hexdigest() != r["prompt_sha256"]:
            raise ValueError(f"prompt {r['id']} does not match its recorded sha256")
    return rows


def request_params(model, prompt_text):
    """The only request shape the audit sends. Identical on every model except `model`."""
    return {
        "model": model,
        "max_tokens": C.MAX_TOKENS,
        "output_config": {"effort": C.EFFORT},
        "messages": [{"role": "user", "content": prompt_text}],
    }


def custom_id(batch, model, prompt_id, pass_no):
    cid = f"{batch}-{C.MODELS[model]}-{prompt_id}-p{pass_no}"
    assert CUSTOM_ID_RE.match(cid), cid
    return cid


def build(batch):
    which, models, pass_no = C.BATCHES[batch]
    prompts = load_prompts(which)
    reqs = []
    for p in prompts:
        for m in models:
            reqs.append({
                "custom_id": custom_id(batch, m, p["id"], pass_no),
                "batch": batch, "model": m, "prompt_id": p["id"], "pass": pass_no,
                "tier": p["tier"], "topic": p["topic"],
                "params": request_params(m, p["prompt"]),
            })
    random.Random(f"{C.SEED}-{batch}").shuffle(reqs)  # deterministic, models interleaved
    return reqs


def input_token_bound(req):
    """Pre-registered conservative bound: bytes/2 + 50 (PREREG §3.2)."""
    return len(req["params"]["messages"][0]["content"].encode("utf-8")) / 2 + 50


_COUNTS = None


def counted_input_tokens():
    """(model, prompt text) -> real input tokens from the saved count_tokens files (runs/checks/count_tokens*.jsonl)."""
    global _COUNTS
    if _COUNTS is None:
        _COUNTS = {}
        files = sorted((C.ROOT / "runs" / "checks").glob("count_tokens*.jsonl"))
        if files:
            meta = {r["custom_id"]: r for b in C.BATCH_ORDER for r in build(b)}
            for f in files:
                for line in open(f, encoding="utf-8"):
                    rec = json.loads(line)
                    req = meta.get(rec["custom_id"])
                    if req:
                        _COUNTS[(req["model"], req["params"]["messages"][0]["content"])] = rec["input_tokens"]
    return _COUNTS


def worst_case_cost(reqs, use_counts=True):
    """Every call billed and hitting max_tokens, batch prices.
    Amendment 1 (D-055): input uses the real count_tokens figure when one exists, else the bytes/2+50 bound."""
    counts = counted_input_tokens() if use_counts else {}
    total = 0.0
    for r in reqs:
        pin, pout = C.BATCH_PRICE[r["model"]]
        tin = counts.get((r["model"], r["params"]["messages"][0]["content"]), input_token_bound(r))
        total += tin * pin / 1e6 + C.MAX_TOKENS * pout / 1e6
    return total


def plan_hash(reqs):
    blob = json.dumps([{k: r[k] for k in ("custom_id", "params")} for r in reqs], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()
