"""Pre-registered worst-case cost bound (PREREG §3.2). Recompute with: python3 -I analysis/worst_case_cost.py
Assumes every call is billed and hits max_tokens. Input tokens are bounded by bytes/2 + 50 per call;
step 2 must confirm with the free count_tokens endpoint that real counts are below this bound."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
BATCH_PRICE = {  # USD per million tokens, Message Batches API (docs: batch-processing#pricing, retrieved 2026-12-22)
    "claude-opus-5-6": (2.00, 10.00), "claude-opus-5-5": (2.00, 10.00), "claude-opus-5": (2.50, 12.50)}
main = [json.loads(l) for l in open(ROOT/"prompts/prompts.jsonl")]
smoke = [json.loads(l) for l in open(ROOT/"prompts/smoke_prompts.jsonl")]
def in_bound(rows): return sum(len(r["prompt"].encode()) / 2 + 50 for r in rows)
# calls: smoke on all 3 models once; pass 1 on all 3 models; passes 2-3 on Opus 5.6 only
plan = {"claude-opus-5-6": (len(smoke) + 3 * len(main), in_bound(smoke) + 3 * in_bound(main)),
        "claude-opus-5-5": (len(smoke) + len(main), in_bound(smoke) + in_bound(main)),
        "claude-opus-5":   (len(smoke) + len(main), in_bound(smoke) + in_bound(main))}
LIMIT = 6.00
def total(max_tokens):
    t = 0.0
    for m, (calls, intok) in plan.items():
        pin, pout = BATCH_PRICE[m]
        t += intok * pin / 1e6 + calls * max_tokens * pout / 1e6
    return t
if __name__ == "__main__":
    for m, (c, i) in plan.items(): print(f"{m}: {c} calls, input bound {i:,.0f} tokens")
    for mt in (400, 500, 600, 650, 700):
        print(f"max_tokens={mt}: worst case ${total(mt):.3f}")
    best = max(mt for mt in range(100, 5000, 100) if total(mt) < LIMIT)
    print("largest multiple of 100 under $6:", best, f"(worst case ${total(best):.3f})")
