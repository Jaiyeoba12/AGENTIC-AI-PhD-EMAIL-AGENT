"""
Spell/Grammar Check: optional step before send. Uses gpt-4o-mini to suggest corrections.
Returns (corrected_body, list of suggested changes or empty).
"""
import os
from openai import OpenAI

from config import OPENAI_MODEL


def check_email(
    subject: str,
    body: str,
    model: str = OPENAI_MODEL,
    api_key: str | None = None,
) -> tuple[str, str]:
    """
    Check subject and body for spelling and grammar. Returns (corrected_subject, corrected_body).
    If API fails, returns originals.
    """
    client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
    if not client.api_key:
        return subject, body
    prompt = f"""Check the following email for spelling and grammar. Preserve the meaning and tone. Output ONLY two lines in this exact format:
Subject: <corrected subject line>
Body:
<corrected body, same line breaks as needed>

Email to check:
Subject: {subject}

Body:
{body}"""
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=1000,
        )
        text = (resp.choices[0].message.content or "").strip()
        if "Subject:" in text and "Body:" in text:
            parts = text.split("Body:", 1)
            sub = parts[0].replace("Subject:", "").strip()
            bod = parts[1].strip() if len(parts) > 1 else body
            return sub, bod
        return subject, body
    except Exception:
        return subject, body
