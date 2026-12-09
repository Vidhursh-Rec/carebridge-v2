"""One-time codes: create, send through a swappable sender, verify.

Senders (OTP_SENDER env):
  log       development: the code is written to the server log. Refuses to run in production.
  whatsapp  WhatsApp Cloud API test number (later).
  telegram  Telegram bot (later).
Codes are stored only as hashes, live OTP_TTL_MINUTES, allow OTP_MAX_ATTEMPTS tries, and work once.
"""
import hmac
import logging

from fastapi import HTTPException

from app.config import APP_ENV, OTP_MAX_ATTEMPTS, OTP_SENDER, OTP_TTL_MINUTES
from app.security import hash_secret, mask_phone, new_otp

log = logging.getLogger("otp")

_TEXT = {
    "en": "Your CareBridge code is {code}. It expires in {minutes} minutes. Never share it.",
    "ta": "உங்கள் CareBridge குறியீடு {code}. {minutes} நிமிடங்களில் காலாவதியாகும். யாரிடமும் பகிர வேண்டாம்.",
    "hi": "आपका CareBridge कोड {code} है। यह {minutes} मिनट में समाप्त होगा। इसे किसी से साझा न करें।",
}


def otp_text(code: str, language: str = "en") -> str:
    return _TEXT.get(language, _TEXT["en"]).format(code=code, minutes=OTP_TTL_MINUTES)


class LogSender:
    name = "log"

    def send(self, phone: str, code: str, purpose: str, language: str) -> None:
        if APP_ENV == "production":
            raise RuntimeError("The log OTP sender must not be used in production")
        log.warning("DEV OTP for %s (%s): %s", mask_phone(phone), purpose, code)


class WhatsAppSender:
    """WhatsApp Cloud API test number: free, sends only to up to 5 verified numbers."""
    name = "whatsapp"

    def send(self, phone: str, code: str, purpose: str, language: str) -> None:
        raise NotImplementedError("WhatsApp sender comes later (needs a Meta app + test number)")


class TelegramSender:
    """Telegram bot: the user links their chat once via t.me/<bot>?start=<token>."""
    name = "telegram"

    def send(self, phone: str, code: str, purpose: str, language: str) -> None:
        raise NotImplementedError("Telegram sender comes later (needs a bot token)")


_SENDERS = {"log": LogSender, "whatsapp": WhatsAppSender, "telegram": TelegramSender}
SENDER = _SENDERS[OTP_SENDER]()


def send_otp(phone: str, code: str, purpose: str, language: str = "en") -> None:
    SENDER.send(phone, code, purpose, language)


def issue_otp(conn, purpose: str, subject: str, phone: str, language: str = "en") -> None:
    """New code for (purpose, subject); older unused codes for it stop working."""
    code = new_otp()
    conn.execute("update otp_codes set used_at = now() where purpose = %s and subject = %s and used_at is null",
                 (purpose, subject))
    conn.execute(
        """insert into otp_codes (purpose, subject, code_hash, expires_at)
           values (%s, %s, %s, now() + make_interval(mins => %s))""",
        (purpose, subject, hash_secret(code), OTP_TTL_MINUTES),
    )
    conn.commit()  # the code must exist before the person can type it
    send_otp(phone, code, purpose, language)


def check_otp(conn, purpose: str, subject: str, code: str) -> bool:
    """True once for the right code. Wrong tries count; after OTP_MAX_ATTEMPTS the code is dead.
    Commits the attempt count itself so a failed try still counts when the request errors."""
    row = conn.execute(
        """select * from otp_codes where purpose = %s and subject = %s and used_at is null
             and expires_at > now() order by created_at desc limit 1 for update""",
        (purpose, subject),
    ).fetchone()
    if not row:
        return False
    if row["attempts"] >= OTP_MAX_ATTEMPTS:
        conn.execute("update otp_codes set used_at = now() where id = %s", (row["id"],))
        conn.commit()
        return False
    ok = hmac.compare_digest(row["code_hash"], hash_secret((code or "").strip()))
    if ok:
        conn.execute("update otp_codes set used_at = now(), attempts = attempts + 1 where id = %s", (row["id"],))
    else:
        conn.execute("update otp_codes set attempts = attempts + 1 where id = %s", (row["id"],))
        conn.commit()
    return ok


def bad_otp() -> HTTPException:
    return HTTPException(401, {"code": "BAD_OTP", "message": "That code is wrong or has expired"})
