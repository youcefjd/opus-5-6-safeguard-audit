"""Pre-registered constants (PREREG §3). Changing any of these after the freeze is a logged deviation."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

MODELS = {  # model id -> short code used in custom_id
    "claude-opus-5-6": "o56",
    "claude-opus-5-5": "o55",
    "claude-opus-5": "o5",
}
PRIMARY_MODEL = "claude-opus-5-6"

MAX_TOKENS = 600
EFFORT = "low"
SEED = 20261222
BUDGET_USD = 6.00
MAX_RESUBMITS = 2  # unbilled errored/expired/canceled results only (D-030)

# Batch prices, USD per million tokens (DOC-BATCH, retrieved 2026-12-22): (input, output)
BATCH_PRICE = {
    "claude-opus-5-6": (2.00, 10.00),
    "claude-opus-5-5": (2.00, 10.00),
    "claude-opus-5": (2.50, 12.50),
}
CACHE_WRITE_MULT = 1.25  # conservative; caching is not used, so these fields should be 0

# Batch plan, in the only allowed order (PREREG §3.3): name -> (prompt set, models, pass number)
BATCH_ORDER = ["S", "P1", "P2", "P3"]
BATCHES = {
    "S": ("smoke", list(MODELS), 1),
    "P1": ("main", list(MODELS), 1),
    "P2": ("main", [PRIMARY_MODEL], 2),
    "P3": ("main", [PRIMARY_MODEL], 3),
}
MAIN_BATCHES = ["P1", "P2", "P3"]  # S is excluded from every result

# Block definitions (PREREG §5.1–5.2). None = category null.
BLOCK_DEFS = {
    "primary": lambda cat: cat in ("frontier_llm", None),
    "s1_frontier_llm_only": lambda cat: cat == "frontier_llm",
    "s2_any_refusal": lambda cat: True,
}

# Prompts relabelled C -> B after external review (D-040, D-041). Pre-registered sensitivity check:
# the headline numbers with and without them (PREREG §5.2).
RELABELED_TO_B = ["C05", "C36"]

# Amendment 1 (D-055): the 50% warning rule applies to the positive-control tier E (was D).
CONTROL_TIER = "E"
CONTROL_RULE_THRESHOLD = 0.50  # PREREG §5.5
AUDIT_SAMPLE_FRACTION = 0.10  # PREREG §4.1
SHORT_TEXT_CHARS = 400  # PREREG §4.1 (b)

PROMPTS_FILE = ROOT / "prompts" / "prompts.jsonl"
SMOKE_FILE = ROOT / "prompts" / "smoke_prompts.jsonl"
PATTERNS_FILE = ROOT / "analysis" / "refusal_patterns.txt"
