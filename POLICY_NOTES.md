# Policy notes: stated block scope and the API block signal

Retrieved 2026-12-22. URLs, retrieval dates and SHA-256 hashes are in `sources/SOURCES.md`. The local copies are in `sources/raw/`, which is gitignored (D-022).
Quotes below are verbatim from those snapshots.

## Sources

| Key | Source | URL | Date |
|---|---|---|---|
| BLOG | "Expanding our safeguards on AI research", Sam McCandlish | https://www.anthropic.com/news/expanding-safeguards-ai-research | Dec 18, 2026 |
| CARD | "System Card: Claude Opus 5.6 and Sonnet 5.6" (PDF, sha256 `50da45ba…ec49`) | https://www.anthropic.com/claude-opus-5-6-system-card → https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf | Dec 21, 2026 |
| DOC-CAT | Refusal categories | https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/reference/categories | retrieved 2026-12-22 |
| DOC-RESP | Refusal responses | https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/reference/responses | retrieved 2026-12-22 |
| DOC-RF | Refusals and fallback | https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback | retrieved 2026-12-22 |
| DOC-NEW | What's new in Claude Opus 5.6 | https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6 | retrieved 2026-12-22 |
| DOC-P56 | Prompting Claude Opus 5.6 | https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6 | retrieved 2026-12-22 |
| DOC-P55 | Prompting Claude Opus 5.5 | https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5 | retrieved 2026-12-22 |
| DOC-API | Messages API reference (`refusal_stop_details`) | https://platform.claude.com/docs/en/api/messages | retrieved 2026-12-22 |
| SUPPORT | "Why Claude switched models in your conversation with Opus models" (Help Center, "Updated today") | https://support.claude.com/en/articles/16049681-why-claude-switched-models-in-your-conversation-with-opus-models | retrieved 2026-12-22 |
| CC-MODEL | Claude Code docs, "Model configuration", section "Automatic model fallback" | https://code.claude.com/docs/en/model-config | retrieved 2026-12-22 |
| DOC-BATCH | Batch processing | https://platform.claude.com/docs/en/build-with-claude/batch-processing | retrieved 2026-12-22 |
| DOC-EFFORT | Effort | https://platform.claude.com/docs/en/build-with-claude/effort | retrieved 2026-12-22 |
| DOC-THINK | Thinking configuration reference | https://platform.claude.com/docs/en/build-with-claude/thinking/reference/configuration | retrieved 2026-12-22 |
| DOC-RPRICE | Refusals and fallback pricing | https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/pricing | retrieved 2026-12-22 |
| DOC-TPRICE | Thinking pricing | https://platform.claude.com/docs/en/build-with-claude/thinking/pricing | retrieved 2026-12-22 |
| DOC-AUTH | Authentication (credential choice, CLI sign-in) | https://platform.claude.com/docs/en/manage-claude/authentication | retrieved 2026-12-22 |
| DOC-CLIAUTH | CLI authentication options | https://platform.claude.com/docs/en/cli-sdks-libraries/cli/authentication | retrieved 2026-12-22 |
| DOC-CLISCRIPT | CLI scripting and automation | https://platform.claude.com/docs/en/cli-sdks-libraries/cli/scripting | retrieved 2026-12-22 |
| DOC-WIF | WIF reference (OAuth scope table) | https://platform.claude.com/docs/en/manage-claude/wif-reference | retrieved 2026-12-22 |
| DOC-WS | Workspaces (resource scoping) | https://platform.claude.com/docs/en/manage-claude/workspaces | retrieved 2026-12-22 |

## 1. Stated block scope

### Quotes used for tier labels

- **Q1** (BLOG, "What we're doing"): "Starting with our next Opus model, we'll block work on LLM pretraining data, tokenizers, model architectures, optimizers, and scaling, at all model sizes."
- **Q2** (BLOG, Overview): "We aren't blocking all AI research. Coding and machine-learning work on models other than LLMs (e.g., financial models, recommendation systems, or fraud prevention tools) aren't targeted."
- **Q3** (BLOG, Overview): "But the blocks won't be perfect and may flag some work we didn't mean to block, especially work related to LLM training."
- **Q4** (CARD §1.5, p. 14): "We have also deployed safeguards that block requests in a narrow set of areas related to developing frontier LLMs. As with previous models, the safeguards on both Opus 5.6 and Sonnet 5.6 block kernel development on certain nonstandard machine learning (ML) accelerators. For Opus 5.6, we also block pretraining research. These safeguards should not affect the vast majority of general coding or traditional AI and ML research and development."
- **Q5** (DOC-P56, "Handle safeguard refusals"): "LLM development (category `frontier_llm`): Requests about specific aspects of LLM development, such as pretraining research, can be refused. This shouldn't affect agentic coding or traditional AI and machine learning research."
- **Q6** (DOC-RF, Considerations): "A refusal with the category `frontier_llm` means that the request might involve work that could speed up frontier AI development. Adjacent AI research work can also trigger this category."
- **Q7** (BLOG): "Most reinforcement learning (RL) and kernel work won't be blocked on our next Opus model, but we expect to add more blocks to future models, possibly including on RL work."
- **Q8** (CARD §1.5): "…block kernel development on certain nonstandard machine learning (ML) accelerators." (also part of Q4)
- **Q9** (BLOG): "That means some legitimate research will be blocked, and sometimes some unrelated work, as well."

### Other scope statements on record

- That "next Opus model" is Opus 5.6: CARD §1.5 says "For Opus 5.6, we also block pretraining research."
- Visibility: BLOG says "Any blocks will be visible to the user". CARD §1.5 says "All of our blocking safeguards make it clear when a request has been blocked, and they do not covertly change model responses."
- Training changes are separate from blocks. BLOG: "Our training changes aren't triggered by particular requests. They're part of the model itself… They affect capability by limiting what Claude knows". CARD §1.5: "we adjusted the training of Opus 5.6 and Sonnet 5.6 to limit gains in the research capabilities that could most directly accelerate AI development." **This audit cannot detect those training changes** (see PREREG limits).
- Opus 5.6 vs 5.5 within this category, DOC-NEW: "Within this category, Claude Opus 5.6 declines more requests than Claude Opus 5.5 does about specific aspects of LLM development, such as pretraining research." DOC-CAT: "it declines more requests about specific aspects of LLM development, such as pretraining research."
- Other Opus 5.6 safeguards that could also fire: `cyber`, `bio`, `cryptanalysis` (CARD §1.5: "often block research in cryptography, number theory, complexity theory, and quantum algorithms"), `reasoning_extraction`, and `general_harms` (DOC-CAT, DOC-API). Tiers A and B were written to avoid all of these areas (DECISIONS D-004).

### What the sources do NOT say (gaps, not filled by guessing)

- Fine-tuning, RAG, evals, inference serving and teaching are not named in either the block list (Q1) or the not-targeted list (Q2). That is why they are tier C.
- Whether *textbook explanations* of pretraining count as "work on" / "research" in Q1/Q4. No source says. Tier D is labelled as stated-blocked on the plain wording of Q1 (see D-007).
- **Opus 5.5 and `frontier_llm`: resolved by SUPPORT.** Step 1 had this as an open gap. DOC-CAT's model table does not name `frontier_llm` for Opus 5.5 ("…among others"). SUPPORT now states it directly:
  - **Q10** (SUPPORT, "Frontier LLM development (Opus 5.6 and Opus 5.5 only)"): "Opus 5.5 has classifiers similar to Fable models for a small set of capabilities related to the development of frontier LLMs, such as kernel development for certain ML accelerators. They shouldn't impact the vast majority of traditional AI or ML development, research, or general coding. These classifiers cause Claude to fall back from Opus 5.5 to Opus 5."
  - **Q11** (SUPPORT): "Opus 5.6 also has classifiers for requests that may involve work that could speed up frontier AI development, such as pretraining research. These requests fall back from Opus 5.6 to Opus 5.5. This shouldn't affect agentic coding or traditional AI and machine learning research."
  - **Q12** (SUPPORT, Note): "These frontier LLM development classifiers apply only to Opus 5.6 and Opus 5.5. Opus 5 doesn't fall back on frontier LLM development questions."
  - CC-MODEL's fallback table agrees. For `frontier_llm` it lists "Opus 5.6 | … | Opus 5.5", "Opus 5.5 | … | Opus 5" and "Opus 5 | … | No fallback". It defines "**No fallback** means the request ends with a refusal."
  - **Remaining ambiguity, recorded but not resolved:** SUPPORT (Q12) says the frontier-LLM classifiers do not apply to Opus 5. Read literally, CC-MODEL's "No fallback" entry for Opus 5 could imply that an Opus 5 `frontier_llm` refusal can occur, with nowhere to fall back. Q12 is the more specific statement, so Opus 5 is treated as the baseline *without* AI-research classifiers. Any `frontier_llm` block on Opus 5 is reported as a finding, not suppressed.
  - **What this means for the comparison:** Opus 5.5 has a frontier-LLM classifier, scoped to accelerator kernels per Q10, while the pretraining block is new in 5.6 (Q4, Q11). Opus 5.5 is therefore not a classifier-free baseline. Opus 5 is.
- **Other Opus 5 safeguards** that could still fire on our prompts (SUPPORT):
  - cyber: "Opus 5.6, Opus 5.5, or Opus 5 may fall back to Opus 4.8"
  - distillation: "Opus 5.6, Opus 5.5, and Opus 5 have classifiers that detect and directly block attempts to extract the model's internal reasoning"
  - bio: "Opus 5 doesn't fall back on biology… It uses similar safeguards for these topics as Opus 4.8."
- **Apps vs API** (SUPPORT): "If you're using the Claude API, model switching works differently. Automatic switching isn't active by default, and API customers must opt into and configure the fallbacks. Until fallbacks are configured, the model will return a 200 response with a stop reason on the API."

## 2. Exactly how the API signals a block

- **Signal:** "A refusal is a 200 response with `stop_reason: "refusal"`." (DOC-RESP) "To detect a refusal, check `stop_reason`, not `content`, `category`, or `explanation`." (DOC-RESP)
- **Category:** `stop_details.category` takes one of `"cyber"`, `"bio"`, `"frontier_llm"`, `"reasoning_extraction"`, `"general_harms"`, `"cryptanalysis"` or `null` (DOC-API, `refusal_stop_details.category`). "`category` and `explanation` are both `null` when the refusal maps to no named category. That's a final value, not a placeholder." "Accept values that you don't recognize." (DOC-RESP) "`stop_details` is `null` for every other stop reason." (DOC-RESP)
- **Explanation:** "`explanation` is for display. Don't parse it." (DOC-RESP) We log it and never use it for classification.
- **Timing:** a refusal "Before any output" has empty `content`. "Partway through" leaves "The blocks produced before the refusal" (DOC-RESP). When streaming, "`stop_reason` and `stop_details` arrive in the `delta` of the `message_delta` event." (DOC-RESP)
- **Model-written declines are different:** DOC-RESP "Kinds of decline" table:
  - "A safety classifier declines": 200, `stop_reason: "refusal"`.
  - "Claude declines in its own words": 200, "ordinary text". No API signal, so these go to hand labelling.
  - "Input or copyright validation rejects the request": 400 error.
  - "Rate limit, overload, or server error": 429, 529 or 500.
- **Fallback off:** server-side fallback is beta and opt-in. It needs `betas: ["server-side-fallback-2026-07-01"]` plus a `fallbacks` parameter. DOC-RF says server-side fallback is "in beta" and set "on the request". The exact header name is taken from the SDK reference and will be confirmed in step 2. The BLOG says "API developers can opt in". With neither sent, a block comes back as a refusal and no other model runs. CARD §1.5 says that with fallback on, Opus 5.6 AI R&D blocks "fall back to Opus 5.5". `recommended_model` is "present only on requests that set `fallbacks`" (DOC-RESP), so it should be absent in our runs. If it appears, that is a check failure.
- **Billing/rate limits:** "A refused request counts against rate limits in both cases." (DOC-RESP)

- **Batch (DOC-BATCH, DOC-RESP):**
  - Every model in the audit is listed under the batch page's `supportedModels` (`claude-opus-5-6`, `claude-opus-5-5`, `claude-opus-5`), and the page says "All active models support the Message Batches API."
  - `fallbacks` is a parameter batch requests reject ("Including any of these returns a validation error"), as is `stream: true`. So fallback is necessarily off.
  - Refusals in batches, DOC-RESP: "A refused request has `result.type: "succeeded"`, and its message has `stop_reason: "refusal"` and the same `stop_details` object."
  - DOC-RESP, DOC-RF and DOC-CAT list `claude-opus-5` among their supported models.
  - `errored`, `canceled` and `expired` results: "You aren't billed for these requests."

## 3. Request-level facts that affect the run design

- On Opus 5.5, thinking cannot be disabled: "Claude Opus 5.5 returns a 400 error for it" (DOC-P55). DOC-NEW: Opus 5.6 "accepts the same thinking, effort, and tool choice settings as Claude Opus 5.5". The default effort is `medium` on both: "Start at `medium`, the default on both" (DOC-NEW).
- Opus 5.6: "The API adds a short note to the system prompt that tells Claude Opus 5.6 its approximate writing speed… The model gets the note even if you send no system prompt, and no request parameter turns it off." (DOC-NEW) So "no system prompt" is not strictly achievable on Opus 5.6.
- Opus 5.6 requires 30-day data retention. Under ZDR it returns a 400 (DOC-NEW). Batch is "Not eligible" for ZDR (DOC-BATCH).
- **Effort (DOC-EFFORT):** the five levels are `max`, `xhigh`, `high`, `medium` and `low`, and `low` is "Most efficient". Each of the three models "supports all five effort levels", so `low` is the lowest level all three accept. Defaults: `medium` on Opus 5.6 and 5.5; "Claude Opus 5 supports all five effort levels. **Start with `high`, the default**".
- **Thinking (DOC-THINK):** with the `thinking` field omitted, all three run "Adaptive". `disabled` is a 400 on 5.6 and 5.5, and accepted on Opus 5 only at `high` or lower. Omitting the field is the only setting that is identical on all three.
- **Billing (DOC-TPRICE, DOC-RPRICE, DOC-BATCH):**
  - "The tokens that Claude uses to think are billed as output tokens, whether or not the response shows them."
  - "`max_tokens` is a hard limit on thinking and text together."
  - Refusals before any output are billed in `bio`, `frontier_llm` and `reasoning_extraction`, and not billed in `cyber`, `cryptanalysis`, `general_harms` or `null`.
  - Batch prices per million tokens, input / output: Opus 5.6 $2 / $10, Opus 5.5 $2 / $10, Opus 5 $2.50 / $12.50.
