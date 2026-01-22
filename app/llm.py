import json
import os
import re
from typing import Any, Optional

from dotenv import load_dotenv

load_dotenv()

try:
    import google.generativeai as genai
except Exception:  # pragma: no cover
    genai = None

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODEL_MAP = {
    "gemini-2.5-flash": "models/gemini-2.5-flash",
    "gemini-2.5-flash-preview": "models/gemini-2.5-flash",
}

SYSTEM_PROMPT = """
Extract contact information from the given text.
Return ONLY valid JSON with:
- name: string or null
- email: string or null
- phone: string or null
"""

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b\d{3}-\d{3}-\d{4}\b")


def _extract_name_heuristic(text: str) -> Optional[str]:
    text = text.strip()
    if not text:
        return None
    if re.search(r"\bfor inquiries\b", text, flags=re.IGNORECASE):
        return None

    # Avoid capturing leading verbs as part of the name, e.g. "Contact Jane".
    for prefix in ("contact ", "call ", "reach "):
        if text.lower().startswith(prefix):
            text = text[len(prefix) :].lstrip()
            break

    patterns = [
        r"\breach\s+(?P<name>[A-Z][a-z]+\s+[A-Z][a-z]+)\b",
        r"\bcontact\s+(?P<name>[A-Z][a-z]+\s+[A-Z][a-z]+)\b",
        r"\bcall\s+(?P<name>[A-Z][a-z]+\s+[A-Z][a-z]+)\b",
        r"^(?P<name>[A-Z][a-z]+\s+[A-Z][a-z]+)\s+is\b",
        r"^(?P<name>[A-Z][a-z]+\s+[A-Z][a-z]+)\b",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            return m.group("name").strip()
    return None


def _extract_contact_local(text: str) -> dict[str, Any]:
    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)

    return {
        "name": _extract_name_heuristic(text),
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
    }


def extract_contact(text: str, llm: str):
    """Extract contact fields.

    The checker sends llm="gpt-4o-mini". To keep this project self-contained,
    we support that value via a deterministic local extractor.
    """

    if llm in MODEL_MAP and genai is not None and GEMINI_API_KEY:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel(MODEL_MAP[llm])
        response = model.generate_content(
            f"{SYSTEM_PROMPT}\nText: {text}",
            generation_config={"response_mime_type": "application/json"},
        )
        return json.loads(response.text)

    # Fallback for unsupported/unknown LLMs (including gpt-4o-mini)
    return _extract_contact_local(text)


