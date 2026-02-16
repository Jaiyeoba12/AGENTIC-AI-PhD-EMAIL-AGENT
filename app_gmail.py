"""
Multi-Agent PhD Email Application — Gmail-style UI.
Features: Professor search (any professor), Sent/Scheduled, CC/BCC, attachments,
theme colors, research summarizer, spell-check, inbox-style layout.
"""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from config import DEFAULT_AFFILIATION, DEFAULT_PROFESSOR, TEST_RECIPIENT
from email_sender import send_email
from data_store import (
    get_sent_emails,
    add_sent_email,
    get_scheduled_emails,
    add_scheduled_email,
    remove_scheduled_email,
)
from orchestrator import (
    run_information_retrieval_agent,
    run_email_writing_agent,
    AGENT_1_NAME,
    AGENT_2_NAME,
    get_workflow_steps,
)
from agents.information_retrieval_agent import ProfessorProfile
from agents.summarizer_agent import summarize_profile
from agents.spellcheck_agent import check_email

load_dotenv(Path(__file__).resolve().parent / ".env")

st.set_page_config(
    page_title="PhD Email — Gmail",
    page_icon="✉️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Theme options for Gmail UI
THEME_COLORS = {
    "Gmail (blue)": "#1a73e8",
    "Ocean": "#0d47a1",
    "Forest": "#2e7d32",
    "Purple": "#6a1b9a",
    "Coral": "#c62828",
    "Teal": "#00695c",
}


def get_gmail_css(primary_color: str) -> str:
    return f"""
<style>
#MainMenu {{ visibility: hidden; }}
footer {{ visibility: hidden; }}
header {{ visibility: hidden; }}
.main .block-container {{ padding: 0 1rem 1rem; max-width: none; }}
.gmail-topbar {{
    display: flex; align-items: center; padding: 8px 16px; background: #fafafa;
    border-bottom: 1px solid #e0e0e0; margin: -1rem -1rem 0 -1rem; margin-bottom: 0;
}}
.gmail-logo {{ font-size: 22px; color: #5f6368; font-weight: 400; margin-right: 24px; }}
.gmail-logo span {{ color: {primary_color}; font-weight: 700; }}
.gmail-search {{ flex: 1; max-width: 720px; background: #f1f3f4; border-radius: 8px; padding: 10px 16px;
    color: #5f6368; font-size: 14px; margin-right: 16px; }}
[data-testid="stSidebar"] {{ background: #f6f8fc !important; padding-top: 0.5rem !important; }}
[data-testid="stSidebar"] .stButton > button:first-of-type {{
    width: 100%; justify-content: flex-start; padding: 10px 24px; border-radius: 0 24px 24px 0;
    background: {primary_color} !important; color: #fff !important; font-weight: 500; border: none; text-align: left;
}}
[data-testid="stSidebar"] .stButton > button:first-of-type:hover {{ opacity: 0.9; }}
.gmail-compose-box {{
    background: #fff; border: 1px solid #e0e0e0; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    padding: 12px 16px; margin: 1rem 0;
}}
.inbox-row {{ padding: 12px 16px; border-bottom: 1px solid #f0f0f0; }}
.inbox-row:hover {{ background: #f5f5f5; }}
.inbox-subject {{ font-weight: 500; color: #202124; }}
.inbox-meta {{ font-size: 12px; color: #5f6368; margin-top: 2px; }}
.inbox-snippet {{ font-size: 13px; color: #5f6368; margin-top: 4px; }}
.stButton > button[kind="primary"] {{ background: {primary_color} !important; color: #fff !important; }}
</style>
"""


def inject_gmail_ui(primary_color: str):
    st.markdown(get_gmail_css(primary_color), unsafe_allow_html=True)
    st.markdown(
        '<div class="gmail-topbar">'
        '☰ '
        '<span class="gmail-logo"><span>PhD</span> Email Agent</span>'
        '<span class="gmail-search">🔍 Search any professor (Google Scholar) · Multi-agent: retrieve → 3 tones → send</span>'
        '</div>',
        unsafe_allow_html=True,
    )


def main():
    # Theme from session state
    if "gmail_primary_color" not in st.session_state:
        st.session_state.gmail_primary_color = "#1a73e8"
    primary_color = st.session_state.gmail_primary_color
    inject_gmail_ui(primary_color)

    # Session state
    if "gmail_view" not in st.session_state:
        st.session_state.gmail_view = "compose"
    if "profile" not in st.session_state:
        st.session_state.profile = None
    if "drafts" not in st.session_state:
        st.session_state.drafts = []
    if "retrieval_done" not in st.session_state:
        st.session_state.retrieval_done = False
    if "chosen_draft_tone" not in st.session_state:
        st.session_state.chosen_draft_tone = None
    if "profile_summary" not in st.session_state:
        st.session_state.profile_summary = None
    if "sent_preview_id" not in st.session_state:
        st.session_state.sent_preview_id = None

    # Sidebar: nav + Quick settings (including professor search & theme)
    with st.sidebar:
        st.markdown("")
        if st.button("✏️ Compose", type="primary", use_container_width=True):
            st.session_state.gmail_view = "compose"
        st.markdown("")
        if st.button("📋 Drafts" + (f" ({len(st.session_state.drafts)})" if st.session_state.drafts else ""), use_container_width=True):
            st.session_state.gmail_view = "drafts"
        if st.button("📤 Sent" + (f" ({len(get_sent_emails())})" if get_sent_emails() else ""), use_container_width=True):
            st.session_state.gmail_view = "sent"
        if st.button("📅 Scheduled" + (f" ({len(get_scheduled_emails())})" if get_scheduled_emails() else ""), use_container_width=True):
            st.session_state.gmail_view = "scheduled"
        st.markdown("")
        if st.button("⚙️ Settings", use_container_width=True):
            st.session_state.gmail_view = "settings"

        st.markdown("---")
        st.caption("Multi-agent · Search any professor")

        with st.expander("Quick settings", expanded=(st.session_state.gmail_view == "settings")):
            # Theme / colors
            key_for_color = next((k for k, v in THEME_COLORS.items() if v == primary_color), list(THEME_COLORS.keys())[0])
            theme_label = st.selectbox(
                "Theme color",
                list(THEME_COLORS.keys()),
                index=list(THEME_COLORS.keys()).index(key_for_color),
                key="gmail_theme_select",
            )
            new_color = THEME_COLORS.get(theme_label, primary_color)
            if new_color != primary_color:
                st.session_state.gmail_primary_color = new_color
                (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()

            # Professor search — any professor (default Michael Zhang)
            st.markdown("**Search any professor (Google Scholar)**")
            professor_name = st.text_input(
                "Professor name",
                value=DEFAULT_PROFESSOR,
                key="gmail_prof_name",
                placeholder="e.g. Michael Zhang, Jane Smith, …",
            )
            professor_affiliation = st.text_input(
                "Affiliation (optional)",
                value=DEFAULT_AFFILIATION,
                key="gmail_prof_aff",
                placeholder="e.g. Saint Mary's University",
            )
            st.caption("Default: Michael Zhang, Saint Mary's. Change to search others.")
            st.markdown("**Your details**")
            applicant_name = st.text_input("Your name", value="", key="gmail_app_name", placeholder="Your name")
            applicant_background = st.text_area("Your background", value="", key="gmail_app_bg", placeholder="e.g. MSc, research interests", height=60)
            st.markdown("**Email**")
            sender_email = st.text_input("Gmail address", value=os.getenv("SENDER_EMAIL", ""), key="gmail_sender")
            use_test_recipient = st.checkbox("Send to test address", value=True, key="gmail_test_recip")
            if use_test_recipient:
                st.caption(f"→ {TEST_RECIPIENT}")

    professor_name = st.session_state.get("gmail_prof_name", DEFAULT_PROFESSOR)
    professor_affiliation = st.session_state.get("gmail_prof_aff", DEFAULT_AFFILIATION)
    applicant_name = st.session_state.get("gmail_app_name", "")
    applicant_background = st.session_state.get("gmail_app_bg", "")
    sender_email = st.session_state.get("gmail_sender", os.getenv("SENDER_EMAIL", ""))
    use_test_recipient = st.session_state.get("gmail_test_recip", True)

    # ----- VIEW: Settings -----
    if st.session_state.gmail_view == "settings":
        st.subheader("Settings")
        st.info("Use **Quick settings** in the sidebar: theme color, **search any professor** (name + affiliation), your details, and Gmail. Then go to **Compose** to run the agents.")
        return

    # ----- VIEW: Sent (inbox-style list + preview) -----
    if st.session_state.gmail_view == "sent":
        sent_list = get_sent_emails()
        if not sent_list:
            st.info("No sent emails yet. Compose and send to see them here.")
            return
        st.subheader("Sent")
        preview_id = st.session_state.get("sent_preview_id")
        for i, item in enumerate(sent_list):
            with st.container():
                col1, col2 = st.columns([4, 1])
                with col1:
                    if st.button(
                        f"**{item.get('subject', 'No subject')}**",
                        key=f"sent_btn_{i}",
                        use_container_width=True,
                    ):
                        st.session_state.sent_preview_id = i if preview_id != i else None
                        (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
                with col2:
                    st.caption(item.get("sent_at", "")[:10])
            st.caption(f"To: {item.get('to', '')} · {item.get('body_snippet', '')[:80]}…")
            if preview_id == i:
                with st.expander("Preview", expanded=True):
                    st.write(f"**To:** {item.get('to')}")
                    st.write(f"**Subject:** {item.get('subject')}")
                    st.write(item.get("body_snippet", ""))
            st.markdown("---")
        return

    # ----- VIEW: Scheduled -----
    if st.session_state.gmail_view == "scheduled":
        sched_list = get_scheduled_emails()
        if not sched_list:
            st.info("No scheduled emails. In Compose you can schedule a message for later.")
            return
        st.subheader("Scheduled")
        for i, item in enumerate(sched_list):
            with st.container():
                st.write(f"**{item.get('subject', 'No subject')}**")
                st.caption(f"To: {item.get('to')} · Send at: {item.get('send_at')}")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Send now", key=f"sched_send_{i}"):
                        # Send this scheduled email (user must have sender in Settings)
                        se = st.session_state.get("gmail_sender", os.getenv("SENDER_EMAIL", ""))
                        if se:
                            ok, msg = send_email(
                                sender_email=se,
                                recipient_email=item.get("to", ""),
                                subject=item.get("subject", ""),
                                body=item.get("body", ""),
                                use_test_recipient=False,
                            )
                            if ok:
                                add_sent_email(item.get("to", ""), item.get("subject", ""), item.get("body", ""), item.get("tone", ""))
                                remove_scheduled_email(i)
                                st.success("Sent.")
                                (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
                            else:
                                st.error(msg)
                        else:
                            st.warning("Set Gmail in Settings.")
                with c2:
                    if st.button("Remove", key=f"sched_remove_{i}"):
                        remove_scheduled_email(i)
                        (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
            st.markdown("---")
        return

    # ----- VIEW: Drafts (inbox-style) -----
    if st.session_state.gmail_view == "drafts":
        if not st.session_state.drafts:
            st.info("No drafts yet. Go to **Compose**, search a professor and run Agent 1 then Agent 2.")
            return
        st.subheader("Drafts")
        for i, d in enumerate(st.session_state.drafts):
            snippet = (d.body[:120] + "…") if len(d.body) > 120 else d.body
            if st.button(f"**{d.tone}** — {d.subject}", key=f"draft_btn_{i}", use_container_width=True):
                st.session_state.chosen_draft_tone = d.tone
                st.session_state.gmail_view = "compose"
                (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
            st.caption(snippet.replace("\n", " "))
            st.markdown("---")
        return

    # ----- VIEW: Compose -----
    st.markdown('<div class="gmail-compose-box">', unsafe_allow_html=True)
    st.markdown("**New message** — Search any professor on Google Scholar, then generate 3 tones and send.")
    st.markdown("")

    # Agent 1 — Search any professor (Google Scholar)
    with st.expander(f"1️⃣ {AGENT_1_NAME} — Search professor on Google Scholar", expanded=not st.session_state.retrieval_done):
        st.caption("Enter any professor name and optional affiliation above in the sidebar, then run below. Default: Michael Zhang.")
        if st.button(f"Run {AGENT_1_NAME} (search Google Scholar)", key="gmail_run_agent1"):
            with st.spinner("Searching Google Scholar for " + (professor_name or "professor") + "…"):
                try:
                    profile = run_information_retrieval_agent(
                        full_name=professor_name or DEFAULT_PROFESSOR,
                        affiliation=professor_affiliation or "",
                        headless=True,
                    )
                    st.session_state.profile = profile
                    st.session_state.retrieval_done = True
                    st.session_state.drafts = []
                    st.session_state.chosen_draft_tone = None
                    st.session_state.profile_summary = None
                    st.success(f"Found: {profile.name}. Run Agent 2 to generate 3 drafts.")
                    (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
                except Exception as e:
                    st.error(str(e))
        if st.session_state.profile:
            p = st.session_state.profile
            st.caption(f"**{p.name}**" + (f" — {p.affiliation}" if p.affiliation else ""))
            if p.research_areas:
                st.caption("Research: " + ", ".join(p.research_areas[:5]))
            # Optional: Summarize profile
            if st.button("Summarize profile (optional)", key="gmail_summarize"):
                with st.spinner("Summarizing…"):
                    summary = summarize_profile(p)
                    st.session_state.profile_summary = summary
                    (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
            if st.session_state.profile_summary:
                st.info(st.session_state.profile_summary)

    # Agent 2 — 3 tones
    with st.expander(f"2️⃣ {AGENT_2_NAME} — Generate 3 drafts (professional, balanced, friendly)", expanded=st.session_state.retrieval_done and not st.session_state.drafts):
        if st.session_state.retrieval_done and st.session_state.profile:
            if not os.getenv("OPENAI_API_KEY"):
                st.warning("Set OPENAI_API_KEY in .env")
            elif st.button(f"Run {AGENT_2_NAME}", key="gmail_run_agent2"):
                with st.spinner("Generating 3 emails…"):
                    try:
                        drafts = run_email_writing_agent(
                            profile=st.session_state.profile,
                            applicant_name=applicant_name or "The Applicant",
                            applicant_background=applicant_background,
                        )
                        st.session_state.drafts = drafts
                        st.session_state.chosen_draft_tone = drafts[0].tone if drafts else None
                        st.success("3 drafts ready. Choose a tone below and send.")
                        (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
                    except Exception as e:
                        st.error(str(e))
        else:
            st.caption("Run Agent 1 first (search a professor).")
    st.markdown("")

    # Compose form: To, CC, BCC, Subject, Body, attachments, spell-check, Send / Schedule / Discard
    if st.session_state.drafts:
        tones = [d.tone for d in st.session_state.drafts]
        chosen = st.selectbox(
            "Choose tone (one of 3 drafts)",
            options=tones,
            index=tones.index(st.session_state.chosen_draft_tone) if st.session_state.chosen_draft_tone in tones else 0,
            key="gmail_tone_select",
        )
        draft = next(d for d in st.session_state.drafts if d.tone == chosen)
        to_display = TEST_RECIPIENT if use_test_recipient else (professor_name or "Professor")
        st.text_input("To", value=to_display, key="gmail_to_display", disabled=True)
        cc = st.text_input("Cc", value="", key="gmail_cc", placeholder="Optional, comma-separated")
        bcc = st.text_input("Bcc", value="", key="gmail_bcc", placeholder="Optional, comma-separated")
        sub_key = f"gmail_sub_{chosen}"
        body_key = f"gmail_body_{chosen}"
        subject = st.text_input("Subject", value=draft.subject, key=sub_key)
        body = st.text_area("Body", value=draft.body, height=260, key=body_key)
        # Attachments
        attachments = st.file_uploader("Attachments (optional)", accept_multiple_files=True, key="gmail_attachments")
        attachment_paths = []
        if attachments:
            import tempfile
            for f in attachments:
                with tempfile.NamedTemporaryFile(delete=False, suffix=Path(f.name).suffix) as tmp:
                    tmp.write(f.getvalue())
                    attachment_paths.append(tmp.name)
        # Spell / grammar check
        if st.button("Check spelling & grammar (optional)", key="gmail_spellcheck"):
            sub_val = st.session_state.get(sub_key, draft.subject)
            body_val = st.session_state.get(body_key, draft.body)
            new_sub, new_body = check_email(sub_val, body_val)
            st.session_state[sub_key] = new_sub
            st.session_state[body_key] = new_body
            st.success("Suggestions applied. Review the subject and body above.")
            (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
        st.caption("Edit above if needed. Human-in-the-loop: approve then Send.")

        schedule_at = st.text_input("Schedule send at (optional, e.g. 2025-03-01 14:00)", key="gmail_schedule_time", placeholder="Leave empty to send now")
        col1, col2, col3, _ = st.columns([1, 1, 1, 2])
        with col1:
            send_click = st.button("Send", type="primary", key="gmail_send")
        with col2:
            schedule_click = st.button("Schedule send", key="gmail_schedule")
        with col3:
            discard_click = st.button("Discard", key="gmail_discard")

        if send_click:
            sub = st.session_state.get(sub_key, draft.subject)
            body_text = st.session_state.get(body_key, draft.body)
            if not sender_email:
                st.warning("Add your Gmail in Settings.")
            else:
                ok, msg = send_email(
                    sender_email=sender_email,
                    recipient_email=professor_name or "",
                    subject=sub,
                    body=body_text,
                    use_test_recipient=use_test_recipient,
                    cc=st.session_state.get("gmail_cc") or None,
                    bcc=st.session_state.get("gmail_bcc") or None,
                    attachment_paths=attachment_paths if attachment_paths else None,
                )
                if ok:
                    add_sent_email(to_display, sub, body_text, chosen)
                    st.success(msg)
                else:
                    st.error(msg)
        if schedule_click:
            sub = st.session_state.get(sub_key, draft.subject)
            body_text = st.session_state.get(body_key, draft.body)
            send_at = st.session_state.get("gmail_schedule_time", "").strip() or "Later"
            add_scheduled_email(to_display, sub, body_text, send_at, chosen)
            st.success("Added to Scheduled. Go to **Scheduled** to send now or remove.")
            (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()
        if discard_click:
            st.info("Draft discarded. You can generate again from Agent 2.")
    else:
        st.caption("Run Agent 1 (search any professor), then Agent 2, to see the compose form.")

    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()
