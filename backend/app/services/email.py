"""Email notifier — only sends if SMTP is configured. In MVP this is normally a no-op."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger(__name__)


def notify_new_lead(*, to_address: str, lead_subject: str, lead_body: str) -> bool:
    """Send a notification about a new lead.

    Returns True if the email was sent, False if SMTP is not configured.
    Never raises — failures are logged.
    """
    if not settings.smtp_configured:
        logger.info("SMTP not configured — skipping email notification for lead")
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = lead_subject
        msg["From"] = settings.SMTP_FROM
        msg["To"] = to_address
        msg.set_content(lead_body)

        with smtplib.SMTP(settings.SMTP_HOST, int(settings.SMTP_PORT)) as s:
            s.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            s.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Failed to send lead email: %s", exc)
        return False
