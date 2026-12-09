import os
from datetime import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing environment variable: {name}")
    return value


SUPABASE_URL = _required("SUPABASE_URL").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = _required("SUPABASE_SERVICE_ROLE_KEY")
DATABASE_URL = _required("DATABASE_URL")
SUPABASE_STORAGE_BUCKET = os.getenv("SUPABASE_STORAGE_BUCKET", "discharge-docs")

GROQ_API_KEY = _required("GROQ_API_KEY")
GROQ_EXTRACT_MODEL = os.getenv("GROQ_EXTRACT_MODEL", "openai/gpt-oss-120b")
GROQ_TRANSLATE_MODEL = os.getenv("GROQ_TRANSLATE_MODEL", "openai/gpt-oss-20b")

JWT_SECRET = _required("JWT_SECRET")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "15"))
REFRESH_DAYS_PATIENT = int(os.getenv("REFRESH_DAYS_PATIENT", "30"))   # patient + family
REFRESH_HOURS_STAFF = int(os.getenv("REFRESH_HOURS_STAFF", "168"))    # doctor + admin: 7 days (demo-friendly)

APP_ENV = os.getenv("APP_ENV", "development")
# Only the management website calls the API from a browser; the mobile app needs no CORS.
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
                if o.strip()]

# OTP delivery: log (development: code goes to the server log) | whatsapp | telegram
OTP_SENDER = os.getenv("OTP_SENDER", "log")
OTP_TTL_MINUTES = 5
OTP_MAX_ATTEMPTS = 5
STAFF_DEVICE_TRUST_HOURS = int(os.getenv("STAFF_DEVICE_TRUST_HOURS", "720"))  # staff OTP once per device per 30 days (demo)
INVITE_TTL_HOURS = int(os.getenv("INVITE_TTL_HOURS", "48"))
INVITE_LINK_BASE = os.getenv("INVITE_LINK_BASE", "carebridge://join?i=")
CLAIM_LINK_BASE = os.getenv("CLAIM_LINK_BASE", "carebridge://claim?k=")
# WhatsApp only makes http(s) links tappable. When set (e.g. http://192.168.1.8:8000), invites are shared as
# <PUBLIC_BASE_URL>/l/join/<code>: a tiny page that opens the app (INVITE_LINK_BASE) with the code filled in.
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
CONSENT_NOTICE_VERSION = "2026-12-v1"

# Rate limits and lockout
LOCK_FAILURES = 5                      # failed tries per account/code ...
LOCK_MINUTES = 15                      # ... within this window lock it for the window
IP_FAILURES = int(os.getenv("IP_FAILURES", "30"))  # failed tries per IP in the window
OTP_SENDS_PER_WINDOW = 3               # codes sent per phone / staff account per window

TESSERACT_CMD = os.getenv("TESSERACT_CMD")  # only if tesseract is not on PATH

MAX_UPLOAD_MB = 10

TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")
EMERGENCY_NUMBER = os.getenv("EMERGENCY_NUMBER", "108")
# Printed on the discharge sheet. Demo data is synthetic (a made-up hospital).
HOSPITAL_NAME = os.getenv("HOSPITAL_NAME", "Sundara Bay Medical Centre")
# Live map (demo): nearby places of the hospital group's brand from OpenStreetMap (Overpass API).
GROUP_BRAND = os.getenv("GROUP_BRAND", "Apollo")
OVERPASS_URL = os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter")
HOSPITAL_ADDRESS = os.getenv("HOSPITAL_ADDRESS", "112 Anna Nagar Main Road, Chennai")
MISSED_DOSE_WINDOW_HOURS = int(os.getenv("MISSED_DOSE_WINDOW_HOURS", "4"))  # night: no next slot
MISSED_CHECK_MINUTES = 5

# Upload queue (testing.md, Test 3): uploads return at once; a worker processes them.
QUEUE_POLL_SECONDS = 3
QUEUE_MAX_ATTEMPTS = 5          # then rejected with PROCESSING_FAILED
QUEUE_BACKOFF_SECONDS = 5       # 5, 10, 20, 40 ... (capped) after Groq says "slow down"
QUEUE_BACKOFF_MAX_SECONDS = 300
QUEUE_STUCK_MINUTES = 10        # a doc 'processing' this long (server died) is requeued
EXPO_ACCESS_TOKEN = os.getenv("EXPO_ACCESS_TOKEN") or None


def _window(name: str, default: str) -> tuple[time, time]:
    start, end = os.getenv(name, default).split("-")
    return time.fromisoformat(start.strip()), time.fromisoformat(end.strip())


# Dose marked before its slot ends = Completed, after = Taken late. Next slot start = Missed (Step 5).
SLOT_WINDOWS = {
    "morning": _window("SLOT_MORNING", "06:00-11:00"),
    "afternoon": _window("SLOT_AFTERNOON", "12:00-16:00"),
    "night": _window("SLOT_NIGHT", "18:00-22:00"),
}
APPROVAL_WINDOW_HOURS = int(os.getenv("APPROVAL_WINDOW_HOURS", "12"))
ONGOING_MED_FALLBACK_DAYS = 30  # ongoing med with no follow-up appointment
