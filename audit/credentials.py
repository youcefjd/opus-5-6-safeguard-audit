"""API credentials (D-046): the user's `ant auth login` sign-in, via the SDK's explicit `profile=` argument.

- The client is built with `profile=AUDIT_PROFILE`. Per the SDK (anthropic 2.25.0, Anthropic.__init__ docstring),
  an explicit credential argument means ANTHROPIC_API_KEY / ANTHROPIC_AUTH_TOKEN are NOT consulted.
- The SDK reads the stored OAuth token and refreshes it inside this process. The harness never reads,
  prints, logs or saves the token, and never calls `ant auth print-credentials`.
- base_url is passed explicitly so ANTHROPIC_BASE_URL can't redirect requests.
- The harness refuses to start if ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN is set at all (user rule),
  or if ANTHROPIC_CUSTOM_HEADERS is set.
"""
import os

AUDIT_PROFILE = "default"  # the profile `ant auth status` shows as active (D-046)
API_BASE_URL = "https://api.anthropic.com"
FORBIDDEN_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_CUSTOM_HEADERS")


class CredentialError(RuntimeError):
    pass


def make_client(max_retries=2):
    if os.environ.get("AUDIT_ALLOW_API") != "1":
        raise RuntimeError("Live API calls are disabled. The user must approve, then set AUDIT_ALLOW_API=1.")
    bad = [v for v in FORBIDDEN_ENV if os.environ.get(v)]
    if bad:
        raise CredentialError(f"Unset {', '.join(bad)} first; the audit uses only the ant sign-in.")
    import anthropic
    return anthropic.Anthropic(profile=AUDIT_PROFILE, base_url=API_BASE_URL, max_retries=max_retries)
