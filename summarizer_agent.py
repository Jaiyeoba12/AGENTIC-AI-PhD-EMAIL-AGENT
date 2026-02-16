"""
Research Summarizer: optional step that summarizes a professor profile in 2–3 sentences.
Uses gpt-4o-mini. Helps the Email Writing Agent by providing a concise research summary.
"""
import os
from openai import OpenAI

from agents.information_retrieval_agent import ProfessorProfile
from config import OPENAI_MODEL


def summarize_profile(
    profile: ProfessorProfile,
    model: str = OPENAI_MODEL,
    api_key: str | None = None,
) -> str:
    """
    Return a short (2–3 sentence) summary of the professor's research and profile.
    If API fails, returns profile.summary as fallback.
    """
    client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
    if not client.api_key:
        return profile.summary
    prompt = f"""Summarize this academic profile in 2–3 clear sentences for a PhD applicant. Focus on name, affiliation, research areas, and one or two notable publication themes. Be factual and concise.

Profile:
{profile.summary}

If there are publications or research interests listed, mention them briefly. Output only the summary, no preamble."""
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=200,
        )
        text = (resp.choices[0].message.content or "").strip()
        return text if text else profile.summary
    except Exception:
        return profile.summary
