"""Optional LLM layer. Works fully offline without a key; if ANTHROPIC_API_KEY is set, the Coach explanation is LLM-written
from the audited evidence only (the verdict itself always comes from the evidence-gated Judge)."""
import os
MODEL = os.getenv("LLM_MODEL", "claude-sonnet-5-5")

def available():
    return bool(os.getenv("ANTHROPIC_API_KEY"))

def ask(system, user, max_tokens=500):
    try:
        import anthropic
        r = anthropic.Anthropic().messages.create(model=MODEL, max_tokens=max_tokens, system=system,
                                                  messages=[{"role": "user", "content": user}])
        return r.content[0].text.strip()
    except Exception:
        return None
