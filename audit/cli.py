"""Command line.
  python -m audit.cli cost                 worst-case cost per batch (no network)
  python -m audit.cli mock-run             full S,P1,P2,P3 run on synthetic data -> runs/mock, results/mock
  python -m audit.cli live --batch S       real batch; refuses unless AUDIT_ALLOW_API=1 (user approval)
  python -m audit.cli analyze --mode live  pre-registered analysis -> results/
"""
import argparse
import json
import shutil

from . import config as C
from . import plan
from .analyze import analyze
from .backends import LiveBackend, MockBackend
from .mock import demo_scenario
from .runner import Run


def frozen_commit():
    """HEAD commit, after checking nothing outside runs/live/ and results/ differs from it (D-051)."""
    import subprocess
    def git(*args):
        return subprocess.run(["git", *args], cwd=C.ROOT, capture_output=True, text=True, check=True).stdout
    head = git("rev-parse", "HEAD").strip()
    dirty = [l for l in git("status", "--porcelain", "--untracked-files=all").splitlines()
             if not (l[3:].startswith("runs/live/") or (l[3:].startswith("results/") and not l[3:].startswith("results/mock")))]
    if dirty:
        raise SystemExit("Refusing live batch: uncommitted changes to frozen files:\n" + "\n".join(dirty[:20]))
    return head


def all_meta():
    meta = {}
    for b in C.BATCH_ORDER:
        for r in plan.build(b):
            meta[r["custom_id"]] = r
    return meta


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["cost", "mock-run", "live", "analyze"])
    ap.add_argument("--batch", choices=C.BATCH_ORDER)
    ap.add_argument("--mode", choices=["mock", "live"], default="mock")
    a = ap.parse_args(argv)
    prompts = [json.loads(l) for l in open(C.PROMPTS_FILE, encoding="utf-8")]

    if a.cmd == "cost":
        tot = 0.0
        for b in C.BATCH_ORDER:
            reqs = plan.build(b)
            w = plan.worst_case_cost(reqs)
            tot += w
            print(f"{b}: {len(reqs)} requests, worst case ${w:.3f}, plan hash {plan.plan_hash(reqs)[:16]}")
        print(f"total worst case ${tot:.3f} (limit ${C.BUDGET_USD:.2f})")
    elif a.cmd == "mock-run":
        out = C.ROOT / "runs" / "mock"
        shutil.rmtree(out, ignore_errors=True)
        run = Run(MockBackend(demo_scenario, all_meta()), out, poll_seconds=0)
        for b in C.BATCH_ORDER:
            run.run_batch(b)
        s = analyze(out, C.ROOT / "results" / "mock", prompts, synthetic=True)
        print(json.dumps({"spent_usd_synthetic": run.ledger["spent_usd"],
                          "headline": s["headline_opus56_AB_blocked_at_least_once"],
                          "control_rule": s["control_validity_rule"]}, indent=2))
    elif a.cmd == "live":
        if not a.batch:
            ap.error("--batch is required")
        commit = frozen_commit()  # refuses unless the plan files are committed and unchanged (D-051)
        run = Run(LiveBackend(), C.ROOT / "runs" / "live")
        run.ledger.setdefault("frozen_commits", []).append({"batch": a.batch, "commit": commit})
        run.run_batch(a.batch)
        print(f"{a.batch} done. Spent so far ${run.ledger['spent_usd']:.4f} of ${C.BUDGET_USD:.2f}")
    elif a.cmd == "analyze":
        s = analyze(C.ROOT / "runs" / a.mode, C.ROOT / "results" / ("mock" if a.mode == "mock" else ""), prompts,
                    synthetic=(a.mode == "mock"))
        print(json.dumps(s["headline_opus56_AB_blocked_at_least_once"], indent=2))


if __name__ == "__main__":
    main()
