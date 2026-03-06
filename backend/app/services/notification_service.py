"""
Notification Service  –  FREE alternatives to Twilio
======================================================
Two free channels:

1. EMAIL  (Gmail SMTP / any SMTP)
   - Uses Python built-in smtplib — NO extra package needed
   - For Gmail: create an App Password at
     https://myaccount.google.com/apppasswords  (2FA must be enabled)
   - Fill SMTP_* vars in .env to activate

2. NTFY.SH  (Web push + Android/iOS app)
   - 100% free & open-source, no account required
   - Subscribers just open https://ntfy.sh/<YOUR_TOPIC> in browser or
     install the ntfy app and subscribe to your topic
   - Fill NTFY_TOPIC in .env to activate
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Tuple

import httpx

from app.config import get_settings

logger   = logging.getLogger(__name__)
settings = get_settings()


# ──────────────────────────────────────────────────────────────────────────────
#  EMAIL via SMTP
# ──────────────────────────────────────────────────────────────────────────────

_EMAIL_PLACEHOLDERS = {"YOUR_GMAIL_APP_PASSWORD", "PASSWORD", "your_password", "", "changeme"}

def _is_email_configured() -> bool:
    return bool(
        settings.smtp_host
        and settings.smtp_user
        and settings.smtp_password not in _EMAIL_PLACEHOLDERS
    )


def send_email_alerts(
    subject: str,
    body: str,
    recipients: List[str],
) -> Tuple[int, List[str]]:
    """
    Send alert e-mails via SMTP.

    Returns (success_count, failed_list).
    Falls back to stub-logging if SMTP is not configured.
    """
    if not recipients:
        return 0, []

    if not _is_email_configured():
        logger.warning(
            "[EMAIL STUB] SMTP not configured. Would have emailed %d recipients.",
            len(recipients),
        )
        for r in recipients:
            logger.info("  -> %s | Subject: %s", r, subject)
        return len(recipients), []   # stub: report as sent

    context = ssl.create_default_context()
    failed: List[str] = []
    success = 0

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as srv:
            srv.ehlo()
            srv.starttls(context=context)
            srv.login(settings.smtp_user, settings.smtp_password)

            for recipient in recipients:
                try:
                    msg = MIMEMultipart("alternative")
                    msg["Subject"] = subject
                    msg["From"]    = f"DisasterResponse AI <{settings.smtp_user}>"
                    msg["To"]      = recipient

                    # plain-text part
                    text_part = MIMEText(body, "plain")
                    # html part
                    html_body = f"""
<html><body style="font-family:Arial,sans-serif;padding:20px;">
  <h2 style="color:#c0392b;">🚨 DisasterResponse AI Alert</h2>
  <p style="font-size:16px;">{body.replace(chr(10),'<br>')}</p>
  <hr>
  <small style="color:#888;">DisasterResponse AI – Emergency Management System</small>
</body></html>"""
                    html_part = MIMEText(html_body, "html")

                    msg.attach(text_part)
                    msg.attach(html_part)

                    srv.sendmail(settings.smtp_user, recipient, msg.as_string())
                    success += 1
                    logger.info("Email sent to %s", recipient)
                except Exception as exc:
                    failed.append(recipient)
                    logger.error("Failed to email %s: %s", recipient, exc)

    except Exception as exc:
        logger.error("SMTP connection failed: %s", exc)
        return 0, recipients

    return success, failed


# ──────────────────────────────────────────────────────────────────────────────
#  NTFY.SH  –  free push notifications (browser + mobile app)
# ──────────────────────────────────────────────────────────────────────────────

_NTFY_BASE = "https://ntfy.sh"

_PRIORITY_MAP = {
    "info":     "default",
    "warning":  "high",
    "critical": "urgent",
}


async def send_ntfy_notification(
    title: str,
    message: str,
    severity: str = "info",
    tags: List[str] | None = None,
) -> bool:
    """
    Publish a push notification to ntfy.sh topic.

    Requirements:
      - Set NTFY_TOPIC in .env  (e.g.  disaster-response-alerts-xyz123)
      - Subscribers open https://ntfy.sh/<topic> in browser  OR
        install the ntfy mobile app and subscribe to the topic.
      - Completely FREE — no account needed.

    Returns True on success, False on failure / not configured.
    """
    topic = settings.ntfy_topic
    if not topic or topic == "your-disaster-topic":
        logger.warning(
            "[NTFY STUB] NTFY_TOPIC not set. Would have pushed: %s", title
        )
        return False

    url  = f"{_NTFY_BASE}/{topic}"
    prio = _PRIORITY_MAP.get(severity.lower(), "default")
    default_tags = ["warning", "rotating_light"] if severity != "info" else ["information_source"]
    tag_list     = tags or default_tags

    headers = {
        "Title":    title,
        "Priority": prio,
        "Tags":     ",".join(tag_list),
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, content=message.encode(), headers=headers)
            resp.raise_for_status()
        logger.info("ntfy.sh notification sent to topic '%s'", topic)
        return True
    except Exception as exc:
        logger.error("ntfy.sh push failed: %s", exc)
        return False


# ──────────────────────────────────────────────────────────────────────────────
#  COMBINED BROADCAST  (called by alerts router)
# ──────────────────────────────────────────────────────────────────────────────

async def broadcast_alert(
    title:      str,
    message:    str,
    severity:   str = "info",
    recipients: List[str] | None = None,
) -> dict:
    """
    Send alert via ALL configured free channels simultaneously.

    Returns a summary dict.
    """
    full_msg = f"[{severity.upper()}] {title}\n\n{message}"

    # 1 — email
    email_list = recipients or []
    email_ok, email_fail = send_email_alerts(
        subject=f"🚨 Disaster Alert [{severity.upper()}]: {title}",
        body=full_msg,
        recipients=email_list,
    )

    # 2 — ntfy.sh push
    ntfy_ok = await send_ntfy_notification(title=title, message=message, severity=severity)

    return {
        "email_configured": _is_email_configured(),
        "email_sent":       email_ok,
        "email_failed":     email_fail,
        "ntfy_configured":  bool(settings.ntfy_topic and settings.ntfy_topic != "your-disaster-topic"),
        "ntfy_sent":        ntfy_ok,
        "total_notified":   email_ok + (1 if ntfy_ok else 0),
    }
