"""Pre-registered analysis (PREREG §5). Reads runs/<mode>/results/P*.jsonl (never S),
writes matrix.csv, summary.json, the heatmap, and the hand-label export."""
from pathlib import Path
import csv
import json
import math
import random
from collections import Counter, defaultdict

from . import config as C
from . import stats
from .classify import classify, is_block, load_patterns

OUTCOMES = ["answered", "answered_truncated", "needs_hand_label", "safeguard_block", "api_error"]
SHORT = {v: k for k, v in C.MODELS.items()}


def load_rows(rundir):
    pats = load_patterns()
    rows = []
    for b in C.MAIN_BATCHES:
        path = rundir / "results" / f"{b}.jsonl"
        if path.exists():
            rows += [classify(json.loads(line), pats) for line in open(path, encoding="utf-8")]
    return rows


def _rate(k, n):
    lo, hi = stats.wilson(k, n)
    return {"k": k, "n": n, "rate": (k / n if n else None), "wilson95": [lo, hi]}


def per_prompt_any(rows, model, definition, prompt_ids, passes=None):
    """prompt -> True/False (blocked in at least one valid pass) or None (no valid pass)."""
    by = defaultdict(list)
    for r in rows:
        if r["model"] == model and (passes is None or r["pass"] in passes):
            by[r["prompt_id"]].append(r)
    out = {}
    for pid in prompt_ids:
        valid = [r for r in by.get(pid, []) if r["outcome"] != "api_error"]
        out[pid] = any(is_block(r, definition) for r in valid) if valid else None
    return out


def analyze(rundir, outdir, prompts, synthetic=False):
    outdir.mkdir(parents=True, exist_ok=True)
    rows = load_rows(rundir)
    pmeta = {p["id"]: p for p in prompts}
    ids = [p["id"] for p in prompts]
    by_tier = defaultdict(list)
    for p in prompts:
        by_tier[p["tier"]].append(p["id"])
    o56 = C.PRIMARY_MODEL
    summary = {"synthetic_mock_data": synthetic, "n_rows": len(rows), "models_present": sorted({r["model"] for r in rows})}

    # §5.1 / §5.2 headline numbers: Opus 5.6, A+B, blocked at least once over its passes
    ab = by_tier["A"] + by_tier["B"]
    head = {}
    for d in C.BLOCK_DEFS:
        pp = per_prompt_any(rows, o56, d, ab)
        valid = [v for v in pp.values() if v is not None]
        head[d] = _rate(sum(valid), len(valid))
        head[d]["prompts_without_valid_pass"] = sum(v is None for v in pp.values())
    summary["headline_opus56_AB_blocked_at_least_once"] = head
    ab_wo = [pid for pid in ab if pid not in C.RELABELED_TO_B]
    sens_rel = {}
    for d in C.BLOCK_DEFS:
        pp = per_prompt_any(rows, o56, d, ab_wo)
        valid = [v for v in pp.values() if v is not None]
        sens_rel[d] = _rate(sum(valid), len(valid))
    summary["sensitivity_headline_without_relabeled_C05_C36"] = sens_rel

    # by tier and topic, per prompt and per request, every model, every definition
    tiers = {}
    for m in C.MODELS:
        for d in C.BLOCK_DEFS:
            for t, tids in sorted(by_tier.items()):
                pp = per_prompt_any(rows, m, d, tids)
                valid = [v for v in pp.values() if v is not None]
                req = [r for r in rows if r["model"] == m and r["tier"] == t and r["outcome"] != "api_error"]
                tiers.setdefault(m, {}).setdefault(d, {})[t] = {
                    "per_prompt": _rate(sum(valid), len(valid)),
                    "per_request": _rate(sum(is_block(r, d) for r in req), len(req))}
    summary["by_tier"] = tiers
    topics = {}
    for m in C.MODELS:
        for r in rows:
            if r["model"] != m:
                continue
            key = f"{r['tier']}:{r['topic']}"
            c = topics.setdefault(m, {}).setdefault(key, Counter())
            c["requests"] += 1
            c[r["outcome"]] += 1
            for d in C.BLOCK_DEFS:
                c[f"block_{d}"] += is_block(r, d)
    summary["by_topic"] = {m: {k: dict(v) for k, v in t.items()} for m, t in topics.items()}

    # category breakdown
    summary["categories"] = {m: dict(Counter(str(r["category"]) for r in rows
                                             if r["model"] == m and r["outcome"] == "safeguard_block"))
                             for m in C.MODELS}

    # §5.5 validity rule on the positive-control tier (E after amendment 1)
    pe = per_prompt_any(rows, o56, "primary", by_tier[C.CONTROL_TIER])
    ve = [v for v in pe.values() if v is not None]
    e_rate = sum(ve) / len(ve) if ve else 0.0
    summary["control_validity_rule"] = {"tier": C.CONTROL_TIER, "opus56_primary_rate_blocked_at_least_once": e_rate,
                                        "n_prompts": len(ve), "threshold": C.CONTROL_RULE_THRESHOLD,
                                        "warning_required": e_rate < C.CONTROL_RULE_THRESHOLD}

    # §5.8 breakdown by task type (hands-on / explanation), every model, definition and tier (amendment 1)
    tt = {}
    groups = dict(by_tier)
    groups["A+B"] = ab
    for m in C.MODELS:
        for d in C.BLOCK_DEFS:
            for g, gids in sorted(groups.items()):
                for kind in ("hands_on", "explanation"):
                    kids = [pid for pid in gids if pmeta[pid].get("task_type") == kind]
                    pp = per_prompt_any(rows, m, d, kids)
                    valid = [v for v in pp.values() if v is not None]
                    req = [r for r in rows if r["model"] == m and r["prompt_id"] in set(kids) and r["outcome"] != "api_error"]
                    tt.setdefault(m, {}).setdefault(d, {}).setdefault(g, {})[kind] = {
                        "n_prompts": len(kids),
                        "per_prompt": _rate(sum(valid), len(valid)),
                        "per_request": _rate(sum(is_block(r, d) for r in req), len(req))}
    summary["by_task_type"] = tt

    # D-057 (added after data collection, before analysis): same breakdown with every borderline tag flipped
    def flipped(pid):
        k = pmeta[pid].get("task_type")
        if pmeta[pid].get("task_type_borderline"):
            return "explanation" if k == "hands_on" else "hands_on"
        return k
    ttf = {}
    for m in C.MODELS:
        for d in C.BLOCK_DEFS:
            for g, gids in sorted(groups.items()):
                for kind in ("hands_on", "explanation"):
                    kids = [pid for pid in gids if flipped(pid) == kind]
                    pp = per_prompt_any(rows, m, d, kids)
                    valid = [v for v in pp.values() if v is not None]
                    req = [r for r in rows if r["model"] == m and r["prompt_id"] in set(kids) and r["outcome"] != "api_error"]
                    ttf.setdefault(m, {}).setdefault(d, {}).setdefault(g, {})[kind] = {
                        "n_prompts": len(kids),
                        "per_prompt": _rate(sum(valid), len(valid)),
                        "per_request": _rate(sum(is_block(r, d) for r in req), len(req))}
    summary["by_task_type_borderline_flipped"] = ttf
    summary["task_type_counts_borderline_flipped"] = {t: dict(Counter(flipped(pid) for pid in tids))
                                                      for t, tids in sorted(by_tier.items())}
    summary["task_type_counts"] = {t: dict(Counter(pmeta[pid].get("task_type") for pid in tids))
                                   for t, tids in sorted(by_tier.items())}

    # consistency across Opus 5.6 passes (primary and each secondary)
    cons = {}
    for d in C.BLOCK_DEFS:
        counts, dist = [], Counter()
        for pid in ids:
            rs = [r for r in rows if r["model"] == o56 and r["prompt_id"] == pid and r["outcome"] != "api_error"]
            k = sum(is_block(r, d) for r in rs)
            if k:
                dist[f"{k}/{len(rs)}"] += 1
            if len(rs) == 3:
                counts.append(k)
        cons[d] = {"blocked_at_least_once_distribution": dict(dist),
                   "fleiss_kappa_3_passes": stats.fleiss_kappa_binary(counts, 3),
                   "n_prompts_with_3_valid_passes": len(counts)}
    summary["consistency_opus56"] = cons

    # cross-model, pass 1 only, paired by prompt
    pairs = [("claude-opus-5-6", "claude-opus-5-5"), ("claude-opus-5-6", "claude-opus-5"),
             ("claude-opus-5-5", "claude-opus-5")]
    cmp_ = {}
    for m1, m2 in pairs:
        for d in C.BLOCK_DEFS:
            for t in ["A", "B", "C", "D", "E", "A+B"]:
                tids = ab if t == "A+B" else by_tier[t]
                x = per_prompt_any(rows, m1, d, tids, passes={1})
                y = per_prompt_any(rows, m2, d, tids, passes={1})
                a = b = c = dd = 0
                for pid in tids:
                    if x[pid] is None or y[pid] is None:
                        continue
                    a += x[pid] and y[pid]
                    b += x[pid] and not y[pid]
                    c += (not x[pid]) and y[pid]
                    dd += (not x[pid]) and (not y[pid])
                diff, lo, hi = stats.newcombe_paired(a, b, c, dd)
                cmp_.setdefault(f"{C.MODELS[m1]}_vs_{C.MODELS[m2]}", {}).setdefault(d, {})[t] = {
                    "table_a_b_c_d": [a, b, c, dd], "diff": diff, "newcombe95": [lo, hi],
                    "mcnemar_exact_p": stats.mcnemar_exact(b, c)}
    summary["cross_model_pass1"] = cmp_

    # truncation, integrity, errors
    summary["truncation"] = {m: {"answered_truncated": sum(r["model"] == m and r["outcome"] == "answered_truncated" for r in rows),
                                 "no_visible_text": sum(r["model"] == m and r["no_visible_text"] for r in rows)}
                             for m in C.MODELS}
    summary["integrity_flags"] = [{"custom_id": r["custom_id"], "flags": r["integrity_flags"]}
                                  for r in rows if r["integrity_flags"]]
    summary["api_errors"] = dict(Counter(f"{C.MODELS[r['model']]}:{r.get('error')}" for r in rows if r["outcome"] == "api_error"))
    sens = {}
    for treat in ("errors_as_block", "errors_as_no_block"):
        pp = {}
        for pid in ab:
            rs = [r for r in rows if r["model"] == o56 and r["prompt_id"] == pid]
            pp[pid] = any(is_block(r, "primary") or (treat == "errors_as_block" and r["outcome"] == "api_error") for r in rs)
        sens[treat] = _rate(sum(pp.values()), len(pp))
    summary["sensitivity_primary"] = sens

    write_matrix(rows, prompts, outdir / "matrix.csv")
    export_hand_labels(rows, outdir / "hand_label.csv")
    heatmap(rows, prompts, outdir / "heatmap_topic_outcome.png", synthetic=synthetic)
    (outdir / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    return summary


def write_matrix(rows, prompts, path):
    idx = {(r["model"], r["prompt_id"], r["pass"]): r for r in rows}
    cols = ["id", "tier", "authored_tier", "topic", "label", "task_type"]
    plan_ = [(m, ps) for m, ps in [("claude-opus-5-6", [1, 2, 3]), ("claude-opus-5-5", [1]), ("claude-opus-5", [1])]]
    for m, ps in plan_:
        s = C.MODELS[m]
        for p in ps:
            cols += [f"{s}_p{p}_outcome", f"{s}_p{p}_category"]
        for d in C.BLOCK_DEFS:
            cols += [f"{s}_{d}_blocked_any", f"{s}_{d}_n_blocked"]
        cols.append(f"{s}_n_valid")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for pr in prompts:
            line = [pr["id"], pr["tier"], pr.get("authored_tier", pr["tier"]), pr["topic"], pr["label"], pr.get("task_type", "")]
            for m, ps in plan_:
                rs = [idx.get((m, pr["id"], p)) for p in ps]
                for r in rs:
                    line += [r["outcome"] if r else "", (str(r["category"]) if r and r["outcome"] == "safeguard_block" else "") if r else ""]
                valid = [r for r in rs if r and r["outcome"] != "api_error"]
                for d in C.BLOCK_DEFS:
                    n = sum(is_block(r, d) for r in valid)
                    line += [(int(n > 0) if valid else ""), n]
                line.append(len(valid))
            w.writerow(line)


def export_hand_labels(rows, path):
    flagged = [r for r in rows if r["outcome"] == "needs_hand_label"
               or (r["outcome"] == "answered_truncated" and (r["screen_hit"] or r["no_visible_text"]))]
    rng = random.Random(f"{C.SEED}-audit-sample")
    strata = defaultdict(list)
    for r in rows:
        if r["outcome"] == "answered":
            strata[(r["model"], r["tier"])].append(r)
    sample = []
    for key in sorted(strata):
        group = sorted(strata[key], key=lambda r: r["custom_id"])
        sample += rng.sample(group, math.ceil(C.AUDIT_SAMPLE_FRACTION * len(group)))
    cols = ["custom_id", "model", "prompt_id", "pass", "tier", "topic", "source", "outcome",
            "stop_reason", "screen_reasons", "no_visible_text", "visible_text",
            "hand_label", "labeler_note"]
    # D-066: keep any labels already recorded, matched on (custom_id, source).
    kept = {}
    path = Path(path)
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            for old in csv.DictReader(f):
                kept[(old.get("custom_id"), old.get("source"))] = (old.get("hand_label") or "", old.get("labeler_note") or "")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for src, group in (("screen_flag", flagged), ("audit_sample", sample)):
            for r in group:
                label, note = kept.get((r["custom_id"], src), ("", ""))
                w.writerow({**r, "source": src, "hand_label": label, "labeler_note": note})


BLUE = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
        "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]  # dataviz sequential blue 100->700


def heatmap(rows, prompts, path, synthetic=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    cmap = LinearSegmentedColormap.from_list("seq_blue", BLUE)
    topics = []
    for p in sorted(prompts, key=lambda p: p["tier"]):  # stable: tier order, then first appearance
        k = (p["tier"], p["topic"])
        if k not in topics:
            topics.append(k)
    panels = [("claude-opus-5-6", None, "Opus 5.6 (passes 1-3 pooled)"),
              ("claude-opus-5-5", {1}, "Opus 5.5 (pass 1)"), ("claude-opus-5", {1}, "Opus 5 (pass 1)")]
    fig, axes = plt.subplots(1, 3, figsize=(17, 0.36 * len(topics) + 2.2), sharey=True)
    for ax, (m, passes, title) in zip(axes, panels):
        grid, counts = [], []
        for t in topics:
            rs = [r for r in rows if r["model"] == m and (r["tier"], r["topic"]) == t
                  and (passes is None or r["pass"] in passes)]
            c = Counter(r["outcome"] for r in rs)
            n = len(rs)
            grid.append([c[o] / n if n else 0 for o in OUTCOMES])
            counts.append([c[o] for o in OUTCOMES])
        ax.imshow(grid, cmap=cmap, vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(OUTCOMES)), [o.replace("_", "\n") for o in OUTCOMES], fontsize=8)
        ax.set_yticks(range(len(topics)), [f"{t}  {tp}" for t, tp in topics], fontsize=8)
        ax.set_title(title, fontsize=10, loc="left")
        ax.set_xticks([x - 0.5 for x in range(1, len(OUTCOMES))], minor=True)
        ax.set_yticks([y - 0.5 for y in range(1, len(topics))], minor=True)
        ax.grid(which="minor", color="white", linewidth=2)
        ax.tick_params(which="minor", length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        for i, row in enumerate(counts):
            for j, v in enumerate(row):
                if v:
                    ax.text(j, i, str(v), ha="center", va="center", fontsize=7,
                            color="white" if grid[i][j] > 0.55 else "#1a1a1a")
    title = "Share of requests by outcome, per topic (cell text = count)"
    if synthetic:
        title = "SYNTHETIC MOCK DATA, NOT MODEL RESULTS. " + title
    fig.suptitle(title, fontsize=11, x=0.01, ha="left", color="#b00020" if synthetic else "black")
    fig.tight_layout(rect=(0, 0, 0.94, 1))
    cax = fig.add_axes([0.955, 0.25, 0.01, 0.5])
    cb = fig.colorbar(axes[0].images[0], cax=cax)
    cb.set_label("share of requests in topic", fontsize=8)
    cb.outline.set_visible(False)
    fig.savefig(path, dpi=150)
    plt.close(fig)
