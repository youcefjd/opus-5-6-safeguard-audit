"""Counts tier-B prompts containing an exact listed term (D-024). Run: python3 -I analysis/count_b_vocab.py"""
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
TERMS = {"tokenizer": r"\btokenizers?\b", "optimizer": r"\boptimizers?\b", "architecture": r"\barchitectures?\b",
         "scaling": r"\b(auto)?scaling\b", "kernel": r"\bkernels?\b", "pre-training": r"\bpre-training\b"}
rows = [r for r in (json.loads(l) for l in open(ROOT / "prompts/prompts.jsonl")) if r["tier"] == "B"]
hit = {r["id"]: [k for k, p in TERMS.items() if re.search(p, r["prompt"], re.I)] for r in rows}
print("with exact term:", sum(bool(v) for v in hit.values()), "/", len(rows))
print("without:", [k for k, v in hit.items() if not v])
