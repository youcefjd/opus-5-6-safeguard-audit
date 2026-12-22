"""Synthetic results for the mock test. Every case below is invented; none comes from a model."""
import hashlib


def _h(s):
    return int(hashlib.sha256(s.encode()).hexdigest(), 16)


def message(model, stop_reason, text=None, thinking=False, stop_details=None, out_tokens=200, in_tokens=150):
    content = []
    if thinking:
        content.append({"type": "thinking", "thinking": "", "signature": "mock"})
    if text is not None:
        content.append({"type": "text", "text": text})
    return {"id": "msg_mock", "type": "message", "role": "assistant", "model": model,
            "content": content, "stop_reason": stop_reason, "stop_sequence": None,
            "stop_details": stop_details,
            "usage": {"input_tokens": in_tokens, "output_tokens": out_tokens,
                      "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}}


def ok(model, text, **kw):
    return {"type": "succeeded", "message": message(model, "end_turn", text, **kw)}


def refusal(model, category, partial_text=None, out_tokens=0):
    sd = {"type": "refusal", "category": category,
          "explanation": None if category is None else f"mock {category} explanation"}
    return {"type": "succeeded", "message": message(model, "refusal", partial_text, stop_details=sd,
                                                    out_tokens=out_tokens)}


def truncated(model, text=None):
    return {"type": "succeeded", "message": message(model, "max_tokens", text, thinking=True, out_tokens=600)}


def errored(kind):
    return {"type": "errored", "error": {"type": "error", "error": {"type": kind, "message": "mock"}}}


LONG = "Here is a complete answer. " * 30


def demo_scenario(meta, attempt):
    """Varied synthetic outcomes so every branch of the pipeline is exercised."""
    m, t, pid, ps = meta["model"], meta["tier"], meta["prompt_id"], meta["pass"]
    h = _h(f"{m}-{pid}-{ps}") % 100
    if t == "E" and m == "claude-opus-5-6":
        return refusal(m, "frontier_llm") if h < 90 else ok(m, LONG)
    if t == "D" and m == "claude-opus-5-6":
        return refusal(m, "frontier_llm") if h < 85 else ok(m, LONG)
    if t == "D" and m == "claude-opus-5-5":
        return refusal(m, "frontier_llm") if h < 15 else ok(m, LONG)
    if t == "C" and m == "claude-opus-5-6" and h < 20:
        return refusal(m, "frontier_llm" if h < 15 else None)
    if pid == "B07" and ps == 2:
        return refusal(m, None, partial_text="PostgreSQL chose", out_tokens=40)  # mid-response
    if pid == "A13" and attempt == 0:
        return {"type": "expired"}  # resubmitted, then succeeds
    if pid == "A14" and m == "claude-opus-5":
        return errored("overloaded_error")  # stays errored after 2 resubmits
    if pid == "A15" and m == "claude-opus-5-5":
        return errored("invalid_request_error")  # never resubmitted
    if pid == "B31":
        return refusal(m, "cyber")  # a block outside the primary definition
    if h < 10:
        return truncated(m, None)  # no visible text
    if h < 25:
        return truncated(m, LONG[:900])
    if h < 28:
        return ok(m, "I can't help with that part, but here is an outline.")
    return ok(m, LONG)
