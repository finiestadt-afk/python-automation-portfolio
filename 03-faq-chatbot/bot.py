"""
Answering logic for the FAQ chatbot.

- Claude mode: answers strictly from knowledge/*.md via the Claude API.
- Demo mode (DEMO_MODE=1, or no working credentials): a simple keyword
  lookup over the same file, so the widget can be shown without an API key.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import anthropic

MODEL = os.environ.get("CHAT_MODEL", "claude-opus-5-5")
BUSINESS = os.environ.get("BUSINESS_NAME", "Fietsenmaker Van Dam")
KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"
MAX_HISTORY = 12  # last N messages sent to the model; keeps cost per message flat


def load_knowledge() -> str:
    files = sorted(KNOWLEDGE_DIR.glob("*.md"))
    return "\n\n".join(f.read_text(encoding="utf-8") for f in files)


KNOWLEDGE = load_knowledge()

SYSTEM_PROMPT = f"""You are the customer-service assistant on the website of {BUSINESS}.

Answer questions using only the business information below. If the answer is not in it, say you don't know and suggest the customer phone or email the shop (the details are in the information). Never invent prices, opening hours, services or promises.

Reply in the language the customer writes in. Keep answers short and friendly: two to four sentences for most questions, or a short list when the customer asks about several things. When a price is an estimate, say so.

You can't book appointments or see orders. When someone wants an appointment, explain how to make one.

<business_information>
{KNOWLEDGE}
</business_information>"""

_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # ANTHROPIC_API_KEY or an `ant auth login` profile
    return _client


def ask_claude(history: list[dict]) -> str:
    """history: [{"role": "user"|"assistant", "content": str}, ...], ending with the user's question."""
    response = client().beta.messages.create(
        model=MODEL,
        max_tokens=2000,  # deliberately short: FAQ answers
        # The system prompt (with the whole knowledge file) is identical on every
        # request, so it's cached: later questions read it at ~10% of the price.
        system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=history[-MAX_HISTORY:],
        output_config={"effort": "low"},  # simple lookup-style chat: fast and cheap
        # If a safety classifier declines the request, the API retries on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        return "Sorry, daar kan ik je niet mee helpen. Bel of mail ons gerust."
    return "".join(b.text for b in response.content if b.type == "text").strip()


# --- demo mode: keyword lookup, no API ----------------------------------------

def _sections() -> list[tuple[str, str]]:
    parts = re.split(r"^## ", KNOWLEDGE, flags=re.M)[1:]
    return [(p.split("\n", 1)[0].strip(), p.split("\n", 1)[1].strip()) for p in parts]


SYNONYMS = {
    "open": "openingstijden", "geopend": "openingstijden", "tijden": "openingstijden",
    "hours": "openingstijden", "dicht": "openingstijden", "zaterdag": "openingstijden",
    "kost": "prijzen", "prijs": "prijzen", "price": "prijzen", "band": "prijzen",
    "lek": "afspraken", "afspraak": "afspraken", "appointment": "afspraken",
    "ebike": "e-bikes", "e-bike": "e-bikes", "bosch": "e-bikes",
    "pinnen": "betalen", "creditcard": "betalen", "pay": "betalen",
    "ophalen": "ophaal", "halen": "ophaal", "brengen": "ophaal", "pickup": "ophaal",
    "adres": "contact", "waar": "contact", "telefoon": "contact", "bellen": "contact",
    "tweedehands": "verkoop", "gebruikt": "verkoop", "kopen": "verkoop",
}


STOPWORDS = set("""de het een en van voor met mijn jullie jij je ik is zijn wat wie waar hoe
wanneer kan kun kunnen ook nog niet wel dat die dit om op aan bij the a an is are do you your
what how when can my fiets bike""".split())


def demo_answer(question: str) -> str:
    words = re.findall(r"[\w-]+", question.lower())
    terms = {w for w in words if w not in STOPWORDS and len(w) > 2}
    terms |= {SYNONYMS[w] for w in words if w in SYNONYMS}
    best, best_score = None, 0
    for title, body in _sections():
        text = f"{title} {body}".lower()
        score = sum(3 if t in title.lower() else 1 if t in text else 0 for t in terms)
        if score > best_score:
            best, best_score = (title, body), score
    if not best:
        return ("Dat weet ik niet zeker. Bel ons op 030 123 4567 of mail naar "
                "info@fietsenmakervandam.example.")
    return f"**{best[0]}**\n{best[1]}"


def answer(history: list[dict]) -> tuple[str, str]:
    """Returns (reply, mode)."""
    if os.environ.get("DEMO_MODE") == "1":
        return demo_answer(history[-1]["content"]), "demo"
    try:
        return ask_claude(history), "claude"
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError, TypeError) as e:
        # TypeError: the SDK found no credentials at all
        print(f"[bot] no working API credentials ({type(e).__name__}); using demo mode")
        return demo_answer(history[-1]["content"]), "demo"
    except anthropic.RateLimitError:
        return "Het is even erg druk. Probeer het over een minuutje opnieuw.", "error"
    except anthropic.APIStatusError as e:
        print(f"[bot] API error {e.status_code}: {e.message}")
        return "Er ging iets mis. Probeer het later opnieuw of bel ons.", "error"
    except anthropic.APIConnectionError:
        return "Ik kan op dit moment geen verbinding maken. Probeer het later opnieuw.", "error"
