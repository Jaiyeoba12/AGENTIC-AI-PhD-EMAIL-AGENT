# PhD Interest Email Agent — Multi-Agent Project

Multi-agent workflow to research professors (e.g. Michael Zhang) and generate PhD interest emails with Human-in-the-Loop approval. Emails are sent via Gmail; for testing, all messages go to the testing email instead professor the actual email address.

## Multi-agent architecture

The project uses **two distinct agents** in a fixed pipeline:

1. **Agent 1 — Information Retrieval Agent**  
   Searches for professor academic info using **Selenium** and Google Scholar. Works for any professor using (name + optional affiliation), not only Michael Zhang.

2. **Agent 2 — Email Writing Agent**  
   Uses **gpt-4o-mini** to write PhD interest emails. It always produces exactly 3 drafts, one per tone (using a professionl tone, balanced time and warm/friendly tone).

The **orchestrator** (`orchestrator.py`) runs Agent 1, then Agent 2 with the retrieved profile. The UI then runs Human-in-the-Loop (review and approve) before sending via Gmail (to the test recipient when enabled).

## Three email tones

The Email Writing Agent generates exactly 3 emails with different tones:

- Professional — formal, concise, formal salutation and closing.
- Balanced — professional but approachable; mix of formal and warm language.
- Friendly/warm — personable and enthusiastic while still respectful.

You choose which of the 3 drafts to edit and send.

## Features

- **Two agents**: Information Retrieval (Selenium) + Email Writing (gpt-4o-mini), coordinated by an orchestrator.
- **Search any professor**: Default is Michael Zhang (Saint Mary's); change name and affiliation to search **any professor** on Google Scholar.
- **Three tones**: Professional, balanced, and friendly/warm drafts every time.
- **Human-in-the-Loop**: Review and edit drafts, then explicitly approve before sending.
- **Gmail sending**: CC, BCC, and file attachments supported; test mode sends to test recipient (in this case Zhang.Michael@smu.ca)`.
- **Sent list**: Emails you send are stored and listed (inbox-style in Gmail UI; expandable in standard UI).
- **Scheduled send** (Gmail UI): Save a message for later; send or remove from the **Scheduled** view.
- **Optional steps**: Research summarizer (summarize professor profile), spell/grammar check before send.
- **Theme colors**: Customize accent color (both UIs); Gmail UI offers several themes (Gmail blue, Ocean, Forest, Purple, Coral, Teal).
- **Streamlit UIs**: Standard (`app.py`) and Gmail-style (`app_gmail.py`) with Compose, Drafts, Sent, Scheduled, Settings.

## Setup

### 1. Environment

- Python 3.10+ recommended.
- Install dependencies with **uv**:

```bash
cd "AGENTIC AI PROJECT 3- EMAIL AGENT"
uv venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
uv sync
```

If you prefer classic `pip`:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment variables

Copy `.env.example` to `.env` and fill in:

- `OPENAI_API_KEY` — your OpenAI API key (for gpt-4o-mini).
- `SENDER_EMAIL` — your Gmail address.
- `APP_PASSWORD` — Gmail app password (requires [2-step verification](https://support.google.com/accounts/answer/185833) and then [create an app password](https://myaccount.google.com/apppasswords)).
- `TEST_RECIPIENT` — optional; defaults to `Michael.Zhang@smu.ca`.

### 3. Chrome for Selenium

The Information Retrieval Agent uses Chrome. Install [Chrome](https://www.google.com/chrome/) if needed. `webdriver-manager` will download the matching ChromeDriver automatically.

## Run the app

From the project root:

**Standard UI:**
```bash
uv run streamlit run app.py
```

**Gmail-style UI** (same multi-agent workflow, looks like Gmail):
```bash
uv run streamlit run app_gmail.py
```

Then:

1. **Agent 1**: Enter professor name (and optional affiliation), click Run Information Retrieval Agent (in Compose or in the expander).
2. **Agent 2**: Optionally enter your name and background (sidebar or Settings), then click *Run Email Writing Agent* to get 3 drafts (professional, balanced, friendly).
3. **Human-in-the-Loop**: Choose one of the 3 drafts, edit subject/body if you like, then click *Send* (or Approve & send email in the standard UI). The email goes to the test address (e.g. Michael.Zhang@smu.ca), not to the professor.

In the Gmail UI: 
- Compose (search any professor → Agent 1 → Agent 2 → send/schedule), 
- Drafts (open one of 3 drafts), 
- Sent (inbox-style list), 
- Scheduled (send now or remove), 
- Settings (theme color, professor search, Gmail). 
- Use the sidebar to search any professor by name and affiliation (default: Michael Zhang).

## Project structure

- `orchestrator.py` — Multi-agent pipeline: Agent 1, then Agent 2 (3 tones).
- `app.py` — Standard Streamlit UI; search any professor, Sent list, CC/BCC, attachments, summarizer, spell-check.
- `app_gmail.py` — Gmail-style UI: Compose / Drafts / Sent / Scheduled / Settings, theme colors, same features.
- `data_store.py` — Persists sent and scheduled emails (JSON).
- `config.py` — Test recipient, default professor, model name, EMAIL_TONES.
- `email_sender.py` — Gmail sending with CC, BCC, attachments.
- `agents/information_retrieval_agent.py` — **Agent 1**: Google Scholar (Selenium), any professor.
- `agents/email_writing_agent.py` — **Agent 2**: gpt-4o-mini, 3 drafts.
- `agents/summarizer_agent.py` — Optional: summarize professor profile (gpt-4o-mini).
- `agents/spellcheck_agent.py` — Optional: spell/grammar check before send.
- `.streamlit/config.toml` — Streamlit theme.
- `.env` — API key, Gmail, app password (not committed).

## Notes
- Professor info can also be found on SMU (or other) websites; the current agent focuses on Google Scholar via Selenium.
