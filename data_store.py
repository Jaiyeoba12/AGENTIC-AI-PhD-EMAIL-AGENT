"""
Persistent store for sent emails and scheduled emails (JSON file).
"""
import json
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent
SENT_FILE = DATA_DIR / "sent_emails.json"
SCHEDULED_FILE = DATA_DIR / "scheduled_emails.json"


def _ensure_list(path: Path) -> list:
    if not path.exists():
        return []
    try:
        with open(path, "r") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save(path: Path, data: list) -> None:
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def get_sent_emails() -> list[dict]:
    """List of {to, subject, body_snippet, sent_at, tone}."""
    return _ensure_list(SENT_FILE)


def add_sent_email(to: str, subject: str, body: str, tone: str = "") -> None:
    entry = {
        "to": to,
        "subject": subject,
        "body_snippet": (body[:200] + "…") if len(body) > 200 else body,
        "sent_at": datetime.now().isoformat(),
        "tone": tone,
    }
    data = get_sent_emails()
    data.insert(0, entry)
    _save(SENT_FILE, data)


def get_scheduled_emails() -> list[dict]:
    """List of {to, subject, body, send_at, created_at, tone}."""
    return _ensure_list(SCHEDULED_FILE)


def add_scheduled_email(to: str, subject: str, body: str, send_at: str, tone: str = "") -> None:
    entry = {
        "to": to,
        "subject": subject,
        "body": body,
        "send_at": send_at,
        "created_at": datetime.now().isoformat(),
        "tone": tone,
    }
    data = get_scheduled_emails()
    data.append(entry)
    _save(SCHEDULED_FILE, data)


def remove_scheduled_email(index: int) -> None:
    data = get_scheduled_emails()
    if 0 <= index < len(data):
        data.pop(index)
        _save(SCHEDULED_FILE, data)
