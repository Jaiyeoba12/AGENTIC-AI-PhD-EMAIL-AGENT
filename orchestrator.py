"""
Multi-Agent Orchestrator: coordinates the two agents in a clear pipeline.

Workflow:
  1. Agent 1 — Information Retrieval Agent (Selenium, Google Scholar)
  2. Agent 2 — Email Writing Agent (gpt-4o-mini): produces exactly 3 drafts (professional, balanced, friendly)
  3. Human-in-the-Loop: user reviews and approves before send
  4. Send via Gmail (to test recipient when enabled)

This module makes the multi-agent design explicit: two distinct agents with a defined order.
"""
from __future__ import annotations

from agents.information_retrieval_agent import (
    ProfessorProfile,
    retrieve_professor_info,
)
from agents.email_writing_agent import DraftEmail, generate_emails
from config import EMAIL_TONES

# Agent identifiers for UI and logging
AGENT_1_NAME = "Information Retrieval Agent"
AGENT_2_NAME = "Email Writing Agent"
AGENT_1_DESCRIPTION = "Searches Google Scholar (Selenium) for professor info; works for any professor."
AGENT_2_DESCRIPTION = "Generates exactly 3 PhD interest emails with gpt-4o-mini: professional, balanced, friendly/warm."


def run_information_retrieval_agent(
    full_name: str,
    affiliation: str = "",
    headless: bool = True,
) -> ProfessorProfile:
    """
    Run Agent 1: Information Retrieval Agent.
    Returns a professor profile for use by Agent 2.
    """
    return retrieve_professor_info(
        full_name=full_name,
        affiliation=affiliation,
        headless=headless,
    )


def run_email_writing_agent(
    profile: ProfessorProfile,
    applicant_name: str = "Tomisin_Jaiyeoba",
    applicant_background: str = "",
    **kwargs,
) -> list[DraftEmail]:
    """
    Run Agent 2: Email Writing Agent.
    Always returns exactly 3 draft emails, one per tone: professional, balanced, friendly.
    """
    drafts = generate_emails(
        profile=profile,
        applicant_name=applicant_name,
        applicant_background=applicant_background,
        **kwargs,
    )
    # Guarantee we have exactly 3 tones (assignment requirement)
    assert len(drafts) == len(EMAIL_TONES), (
        f"Email Writing Agent must produce {len(EMAIL_TONES)} drafts (one per tone), got {len(drafts)}"
    )
    return drafts


def get_workflow_steps() -> list[tuple[str, str]]:
    """Return [(agent_name, description), ...] for display in the UI."""
    return [
        (AGENT_1_NAME, AGENT_1_DESCRIPTION),
        (AGENT_2_NAME, AGENT_2_DESCRIPTION),
    ]
