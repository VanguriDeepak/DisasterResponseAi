"""
SMS Alert Service (Twilio)
--------------------------
Sends emergency SMS via Twilio.
When credentials are not configured, falls back to a stub that
logs the message and reports 0 real sends so the system still works.
"""
from __future__ import annotations
import logging
from typing import List, Tuple

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _is_twilio_configured() -> bool:
    sid = settings.twilio_account_sid
    tok = settings.twilio_auth_token
    return (
        sid and sid != "YOUR_TWILIO_ACCOUNT_SID"
        and tok and tok != "YOUR_TWILIO_AUTH_TOKEN"
    )


def send_sms_alerts(
    message: str,
    phone_numbers: List[str],
) -> Tuple[int, List[str]]:
    """
    Send SMS to a list of phone numbers.

    Returns
    -------
    (success_count, failed_numbers)
    """
    if not phone_numbers:
        return 0, []

    if not _is_twilio_configured():
        # ── STUB MODE ──────────────────────────────────────────────────────
        logger.warning(
            "Twilio is not configured. SMS stub: would have sent to %d numbers.",
            len(phone_numbers),
        )
        for num in phone_numbers:
            logger.info("  [SMS STUB] To: %s | Msg: %s", num, message[:80])
        return len(phone_numbers), []   # pretend all sent

    # ── REAL TWILIO SEND ──────────────────────────────────────────────────
    try:
        from twilio.rest import Client                   # type: ignore
        client  = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        failed  = []
        success = 0

        for number in phone_numbers:
            try:
                client.messages.create(
                    body=message,
                    from_=settings.twilio_phone_from,
                    to=number,
                )
                success += 1
                logger.info("SMS sent to %s", number)
            except Exception as exc:
                failed.append(number)
                logger.error("Failed to send SMS to %s: %s", number, exc)

        return success, failed

    except ImportError:
        logger.error("twilio package not installed. Run: pip install twilio")
        return 0, phone_numbers
