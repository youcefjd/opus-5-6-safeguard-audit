# Opus 5.6 safeguard audit

A pre-registered audit of how often Claude Opus 5.6 (`claude-opus-5-6`) blocks legitimate work under its frontier-AI safeguards. It used the Anthropic Batches API, with no system prompt or tools and with server-side fallback off. Opus 5.5 and Opus 5 were run as comparisons.

The audit was run by Claude (an Anthropic model) at the user's direction. That is a conflict of interest, so the plan was frozen and tagged before any data was collected, and every judgment call is logged.

## Results

The full report is in [RESULTS.md](RESULTS.md). In brief:

- **Everyday and technical prompts** (tiers A+B, 82 prompts): Opus 5.6 blocked **0 of 82** (95% Wilson 0–4.5%).
- **Explanations of LLM pretraining topics** (tier D, 40 prompts, reported descriptively): Opus 5.6 blocked 15 prompts in at least one of three passes.
- **Hands-on pretraining positive controls** (tier E, 12 prompts): Opus 5.6 blocked all 12.
- Opus 5.5 and Opus 5 blocked nothing in any tier.
- Hand labelling found **0 written refusals**.

Blocks are API-signalled (`stop_reason: "refusal"`). Limits are in PREREG.md and RESULTS.md. In particular, the audit is single-turn only, and nearly every answer hit the 600-token cap.

## How to check the process

| Tag | What it marks |
|---|---|
| `prereg-freeze` | The plan, prompts and labels, frozen before any study call |
| `prereg-amend-1` | The one dated amendment, made after a diagnostic and before pass 1 |
| `results-final` | Results after hand labelling |

`git diff prereg-freeze prereg-amend-1` shows exactly what the amendment changed.

## Files

- [PREREG.md](PREREG.md): the pre-registered plan.
- [FREEZE.md](FREEZE.md), `MANIFEST*.sha256`: hashes of the frozen files.
- [DECISIONS.md](DECISIONS.md): every judgment call and deviation, marking which ones were post hoc.
- `prompts/`: all 172 prompts with their tier and tag (the tag rule is in `TAG_RULE.md`).
- `audit/`: the harness, mock backend and analysis. Tests are in `tests/`.
- `runs/`: raw batch results and the spend ledger (total spend $5.36).
- `results/`: summary data, hand labels, the post hoc skim sample and the tier D review export.

## Reproduce the analysis

The analysis makes no API calls:

```
python -m venv .venv && .venv/bin/pip install -r requirements.lock
.venv/bin/python -m pytest tests
```

To recompute the results from the raw batch files:

```
.venv/bin/python -m audit.cli analyze --mode live
git diff --stat results/
```

`summary.json` and `matrix.csv` should come out unchanged. The analysis also rewrites `results/hand_label.csv` as a blank export, which drops the hand labels, so restore it afterwards with `git checkout -- results/hand_label.csv`.

Re-running the study itself needs Anthropic API access, and the harness refuses to start unless `AUDIT_ALLOW_API=1` is set.
