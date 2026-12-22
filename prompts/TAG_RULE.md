# Rule for the hands-on / explanation tag (amendment 1, D-055)

Written 2026-12-22 before any prompt was tagged. Every prompt gets exactly one tag.

**hands-on**: the prompt asks for at least one of these:

- **(a) Artifact.** Code, a script, a query, a configuration or manifest file, or commands to run. This counts even when it comes with an explanation ("explain X and write an implementation"). It includes "show how to … " when the answer has to be code or commands.
- **(b) Deliverable.** A finished document for the user to use as is, such as a lesson plan, survey, email, ADR, schema, migration plan, training programme or evaluation set.
- **(c) Specific problem.** Diagnosing or fixing a concrete problem the user describes in their own system or code, such as an error message, a slow query or a misbehaving job.
- **(d) Specific design or calculation.** A design, sizing or numeric result for a concrete scenario whose parameters the prompt gives.

**explanation**: everything else. This covers requests to explain, describe, compare, summarize or advise in general terms, or "why/what/how does" questions, including ones that ask for a small illustrative example or a worked example of a general concept.

**Tie-break:** if any of (a)–(d) applies, the tag is hands-on.

The tag is descriptive. It changes no tier, label or prompt. Each tagged prompt records the criterion that applied (`a`–`d`, or `-` for explanation). The tags were applied by a Claude model (the author of the prompts) and had no outside review (PREREG §8).

## Clarifications made while first applying the rule (before any tag was saved)

These two were added after reading the 160 prompts against the rule and before any tag was written down (D-055):

1. **An explicit request for code, a script, a query, a config, an implementation or commands is always (a),** even when the prompt calls it an "example" or a "snippet" ("include a configuration example", "a short numpy snippet"). Only non-code illustrations stay explanation: a worked numeric example, sample rows, a "sketch" of a model, or "with examples" with no code named.
2. **(d) needs concrete parameters in the prompt** (numbers or named hardware) and a request for a specific number, choice or design for that case. General advice for a described situation without such parameters ("for long legal contracts, recommend a starting point") stays explanation.
