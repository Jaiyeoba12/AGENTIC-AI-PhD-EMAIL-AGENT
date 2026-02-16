"""
Multi-Agent PhD Email Application — Streamlit UI.
Information Retrieval Agent (Selenium) + Email Writing Agent (gpt-4o-mini) + Human-in-the-Loop sending.
"""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from config import DEFAULT_AFFILIATION, DEFAULT_PROFESSOR, TEST_RECIPIENT
from email_sender import send_email
from data_store import get_sent_emails, add_sent_email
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

# Load .env from project root
load_dotenv(Path(__file__).resolve().parent / ".env")

# Page config — run before any other Streamlit code
st.set_page_config(
    page_title="PhD Interest Email Agent",
    page_icon="📬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for a professional, presentable UI
def apply_custom_theme(primary_color: str, background_color: str):
    st.markdown(
        f"""
        <style>
        /* Main container */
        .main .block-container {{ padding-top: 2rem; padding-bottom: 2rem; max-width: 900px; }}
        /* Headers */
        h1 {{ color: {primary_color}; font-weight: 600; margin-bottom: 0.5rem; }}
        h2 {{ color: #2c3e50; font-size: 1.25rem; margin-top: 1.5rem; }}
        h3 {{ color: #34495e; font-size: 1.1rem; }}
        /* Cards */
        .stExpander {{ border-radius: 8px; border: 1px solid #e0e0e0; }}
        div[data-testid="stExpander"] {{ border-radius: 8px; }}
        /* Buttons */
        .stButton > button {{ border-radius: 6px; font-weight: 500; }}
        /* Sidebar */
        [data-testid="stSidebar"] {{ background: linear-gradient(180deg, #f8f9fa 0%, #fff 100%); }}
        /* Success / info boxes */
        .success-box {{ padding: 1rem; border-radius: 8px; background: #d4edda; border-left: 4px solid #28a745; margin: 1rem 0; }}
        .info-box {{ padding: 1rem; border-radius: 8px; background: #e7f3ff; border-left: 4px solid #0d6efd; margin: 1rem 0; }}
        .warning-box {{ padding: 1rem; border-radius: 8px; background: #fff3cd; border-left: 4px solid #ffc107; margin: 1rem 0; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def main():
    # Sidebar: customization and inputs
    with st.sidebar:
        st.markdown("### ⚙️ Settings & Customization")
        primary_color = st.selectbox(
            "Theme accent color",
            ["#1e88e5", "#0d47a1", "#1565c0", "#2e7d32", "#6a1b9a", "#c62828"],
            format_func=lambda x: {
                "#1e88e5": "Blue (default)",
                "#0d47a1": "Dark blue",
                "#1565c0": "Medium blue",
                "#2e7d32": "Green",
                "#6a1b9a": "Purple",
                "#c62828": "Red",
            }.get(x, x),
        )
        apply_custom_theme(primary_color, "#ffffff")

        st.markdown("---")
        st.markdown("### 👤 Search any professor (Google Scholar)")
        professor_name = st.text_input(
            "Professor name",
            value=DEFAULT_PROFESSOR,
            key="prof_name",
            placeholder="e.g. Michael Zhang, Jane Smith — any professor",
        )
        professor_affiliation = st.text_input("Affiliation (optional)", value=DEFAULT_AFFILIATION, key="prof_aff", placeholder="e.g. Saint Mary's University")

        st.markdown("### 📝 Your details (for email personalization)")
        applicant_name = st.text_input("Your name", value="", key="app_name", placeholder="e.g. Jane Smith")
        applicant_background = st.text_area("Your background (optional)", value="", key="app_bg", placeholder="e.g. MSc in CS, interest in ML")

        st.markdown("---")
        st.markdown("### 📧 Email")
        sender_email = st.text_input("Your Gmail address", value=os.getenv("SENDER_EMAIL", ""), key="sender_email", type="default")
        use_test_recipient = st.checkbox("Send to test address (recommended)", value=True, help=f"Emails go to {TEST_RECIPIENT} instead of the professor.")
        if use_test_recipient:
            st.caption(f"Test recipient: {TEST_RECIPIENT}")

    # Session state
    if "profile" not in st.session_state:
        st.session_state.profile = None
    if "drafts" not in st.session_state:
        st.session_state.drafts = []
    if "retrieval_done" not in st.session_state:
        st.session_state.retrieval_done = False
    if "generation_done" not in st.session_state:
        st.session_state.generation_done = False
    if "profile_summary" not in st.session_state:
        st.session_state.profile_summary = None

    # Main content
    st.title("📬 PhD Interest Email Agent")
    with st.expander("Multi-agent workflow (2 agents)", expanded=False):
        for name, desc in get_workflow_steps():
            st.markdown(f"**{name}** — {desc}")
        st.markdown("→ Then **Human-in-the-Loop** (approve) → **Send** via Gmail (test recipient).")
    st.markdown("**Pipeline:** Agent 1 (retrieve) → Agent 2 (3 tones: professional, balanced, friendly) → approve → send.")

    # Step 1: Agent 1 — Information Retrieval (search any professor)
    st.header("1. Agent 1 — Information Retrieval")
    st.caption(f"{AGENT_1_NAME}: Search Google Scholar for any professor. Default: Michael Zhang — change name/affiliation in sidebar to search others.")
    if st.button(f"Run {AGENT_1_NAME}", type="primary", use_container_width=True):
        with st.spinner(f"Running {AGENT_1_NAME}… (Google Scholar, may take a moment)"):
            try:
                profile = run_information_retrieval_agent(
                    full_name=professor_name or DEFAULT_PROFESSOR,
                    affiliation=professor_affiliation or "",
                    headless=True,
                )
                st.session_state.profile = profile
                st.session_state.retrieval_done = True
                st.session_state.generation_done = False
                st.session_state.drafts = []
                st.success(f"{AGENT_1_NAME} finished.")
            except Exception as e:
                st.error(f"Retrieval failed: {e}")
                st.session_state.retrieval_done = False

    if st.session_state.profile:
        p = st.session_state.profile
        with st.expander("View retrieved profile", expanded=True):
            st.markdown(f"**{p.name}**" + (f" — *{p.affiliation}*" if p.affiliation else ""))
            if p.research_areas:
                st.markdown("**Research areas:** " + ", ".join(p.research_areas))
            if p.summary:
                st.text(p.summary)
            if p.publications:
                st.markdown("**Sample publications:**")
                for pub in p.publications[:5]:
                    title = pub.get("title", "")
                    if title:
                        cites = pub.get("citations")
                        year = pub.get("year")
                        extra = " — " + ", ".join(filter(None, [f"{cites} citations" if cites else None, str(year) if year else None]))
                        st.markdown(f"- {title}{extra}")
            if st.button("Summarize profile (optional)", key="summarize_btn"):
                with st.spinner("Summarizing…"):
                    st.session_state.profile_summary = summarize_profile(p)
                    st.rerun() if hasattr(st, "rerun") else st.experimental_rerun()
            if st.session_state.profile_summary:
                st.info(st.session_state.profile_summary)

    # Step 2: Agent 2 — Email Writing (exactly 3 tones)
    st.header("2. Agent 2 — Email Writing (3 tones)")
    st.caption(f"{AGENT_2_NAME}: gpt-4o-mini → professional, balanced, friendly/warm.")
    if st.session_state.retrieval_done and st.session_state.profile:
        if not os.getenv("OPENAI_API_KEY"):
            st.warning("Set OPENAI_API_KEY in your .env file to use the Email Writing Agent.")
        if st.button(f"Run {AGENT_2_NAME}", type="primary", use_container_width=True):
            if not os.getenv("OPENAI_API_KEY"):
                st.error("OPENAI_API_KEY is not set. Add it to .env and restart the app.")
            else:
                with st.spinner(f"Running {AGENT_2_NAME}… (generating 3 emails: professional, balanced, friendly)…"):
                    try:
                        drafts = run_email_writing_agent(
                            profile=st.session_state.profile,
                            applicant_name=applicant_name or "The Applicant",
                            applicant_background=applicant_background,
                        )
                        st.session_state.drafts = drafts
                        st.session_state.generation_done = True
                        st.success(f"{AGENT_2_NAME} finished — 3 drafts (professional, balanced, friendly).")
                    except Exception as e:
                        st.error(f"Generation failed: {e}")
    else:
        st.info("Run Agent 1 (Information Retrieval) first.")

    # Step 3: Human-in-the-Loop — choose draft, optional spell-check, CC/BCC, send
    st.header("3. Human-in-the-Loop — Review & send")
    if st.session_state.drafts:
        chosen = st.radio(
            "Choose which of the 3 drafts to send:",
            options=[d.tone for d in st.session_state.drafts],
            key="chosen_tone",
        )
        draft = next(d for d in st.session_state.drafts if d.tone == chosen)
        st.subheader(f"Draft: {draft.tone}")
        sub_key, body_key = f"final_subject_{chosen}", f"final_body_{chosen}"
        sub = st.text_input("Subject", value=draft.subject, key=sub_key)
        body = st.text_area("Body", value=draft.body, height=280, key=body_key)
        if st.button("Check spelling & grammar (optional)", key="spell_btn"):
            s, b = st.session_state.get(sub_key, draft.subject), st.session_state.get(body_key, draft.body)
            new_s, new_b = check_email(s, b)
            st.session_state[sub_key], st.session_state[body_key] = new_s, new_b
            st.success("Suggestions applied. Review above.")
            st.rerun() if hasattr(st, "rerun") else st.experimental_rerun()
        cc = st.text_input("Cc (optional)", key="cc_input", placeholder="Comma-separated")
        bcc = st.text_input("Bcc (optional)", key="bcc_input", placeholder="Comma-separated")
        attachments = st.file_uploader("Attachments (optional)", accept_multiple_files=True, key="attachments")
        attachment_paths = []
        if attachments:
            import tempfile
            from pathlib import Path
            for f in attachments:
                with tempfile.NamedTemporaryFile(delete=False, suffix=Path(f.name).suffix) as tmp:
                    tmp.write(f.getvalue())
                    attachment_paths.append(tmp.name)
        st.caption("Edit above if needed, then approve & send.")

        col1, col2, _ = st.columns([1, 1, 2])
        with col1:
            approve_send = st.button("Approve & send email", type="primary")
        if approve_send:
            sub = st.session_state.get(sub_key, draft.subject)
            body_text = st.session_state.get(body_key, draft.body)
            if not sender_email:
                st.warning("Please enter your Gmail address in the sidebar.")
            else:
                ok, msg = send_email(
                    sender_email=sender_email,
                    recipient_email=professor_name or "",
                    subject=sub,
                    body=body_text,
                    use_test_recipient=use_test_recipient,
                    cc=cc.strip() or None,
                    bcc=bcc.strip() or None,
                    attachment_paths=attachment_paths if attachment_paths else None,
                )
                if ok:
                    add_sent_email(TEST_RECIPIENT if use_test_recipient else (professor_name or ""), sub, body_text, chosen)
                    st.success(msg)
                else:
                    st.error(msg)
    else:
        st.info("Generate emails in step 2 to see drafts and send.")

    # Sent list (inbox-style)
    sent_list = get_sent_emails()
    if sent_list:
        with st.expander(f"📤 Sent ({len(sent_list)})", expanded=False):
            for i, item in enumerate(sent_list[:10]):
                st.caption(f"**{item.get('subject', 'No subject')}** — To: {item.get('to', '')} · {item.get('sent_at', '')[:10]}")

    # Footer
    st.markdown("---")
    st.caption("Multi-Agent: Agent 1 (search any professor, Selenium) + Agent 2 (3 tones) + HITL + Gmail. Test recipient: " + TEST_RECIPIENT + ".")


if __name__ == "__main__":
    main()
