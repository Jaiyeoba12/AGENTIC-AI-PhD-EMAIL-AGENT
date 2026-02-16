"""
Email Writing Agent: generates PhD interest emails using OpenAI gpt-4o-mini.
Produces three variants: professional, balanced, and friendly/warm.
"""
from dataclasses import dataclass
from openai import OpenAI

from agents.information_retrieval_agent import ProfessorProfile
from config import OPENAI_MODEL


@dataclass
class DraftEmail:
    tone: str
    subject: str
    body: str


SYSTEM_PROMPT = """You are an expert at writing concise, persuasive emails to professors to express interest in pursuing a PhD under their supervision. You use the professor's name, affiliation, and research interests to personalize the email. You never make up facts; you only use information provided about the professor. You output only the email content: a subject line and a body, in a clear format."""

def _build_context(profile: ProfessorProfile, applicant_name: str, applicant_background: str) -> str:
    return f"""Professor information:
{profile.summary}

Applicant name: {applicant_name}
Applicant background (optional): {applicant_background}

Write a short email (2–4 paragraphs) expressing genuine interest in doing a PhD with this professor. Mention specific research areas or publications if available. Do not invent publications or details."""


def _tone_instruction(tone: str) -> str:
    if tone == "professional":
        return "Tone: strictly professional, formal, and concise. Use formal salutation and closing."
    if tone == "balanced":
        return "Tone: balanced—professional but approachable; mix formal and warm language."
    if tone == "friendly":
        return "Tone: friendly and warm; personable and enthusiastic while still respectful."
    return "Tone: professional and respectful."


def _parse_response(content: str, tone: str) -> DraftEmail:
    """Parse model output into subject and body."""
    subject = "PhD inquiry and research interest"
    body = content.strip()
    if "Subject:" in content or "subject:" in content.lower():
        try:
            lines = content.strip().split("\n")
            for i, line in enumerate(lines):
                if line.strip().lower().startswith("subject:"):
                    subject = line.split(":", 1)[1].strip().strip('"\'')
                    body = "\n".join(lines[i + 1 :]).strip()
                    break
        except Exception:
            pass
    return DraftEmail(tone=tone, subject=subject, body=body)


def generate_emails(
    profile: ProfessorProfile,
    applicant_name: str = "Tomisin_Jaiyeoba",
    applicant_background: str = "Analytics_and_Data_Science",
    model: str = OPENAI_MODEL,
    api_key: str | None = None,
) -> list[DraftEmail]:
    """
    Agent 2: Generate exactly 3 draft emails using gpt-4o-mini — one per tone
    (professional, balanced, friendly/warm). Returns len(EMAIL_TONES) drafts.
    """
    from config import EMAIL_TONES
    client = OpenAI(api_key=api_key or __import__("os").getenv("OPENAI_API_KEY"))
    context = _build_context(profile, applicant_name, applicant_background)
    drafts: list[DraftEmail] = []
    for tone in EMAIL_TONES:
        user_msg = f"{context}\n\n{_tone_instruction(tone)}\n\nOutput format:\nSubject: <subject line>\n\n<email body>"
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.7,
                max_tokens=800,
            )
            text = resp.choices[0].message.content or ""
            drafts.append(_parse_response(text, tone))
        except Exception as e:
            drafts.append(
                DraftEmail(
                    tone=tone,
                    subject="PhD inquiry",
                    body=f"[Generation failed for {tone}: {e}. Please try again.]",
                )
            )
    return drafts
