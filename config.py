"""Central configuration loaded from environment variables."""
from __future__ import annotations

import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

_PLACEHOLDER_MARKERS = (
    "change-this",
    "placeholder",
    "set_uzhavan",
    "your_",
    "your-",
    "replace-me",
    "replace_me",
    "changeme",
    "default_secret",
    "secret-key-in-production",
)


def is_placeholder_secret(value: str | None) -> bool:
    """Return True if a secret is empty, bracketed placeholder, or matches known placeholder text."""
    val = (value or "").strip()
    if not val:
        return True
    if val.startswith("<") and val.endswith(">"):
        return True
    low = val.lower()
    return any(marker in low for marker in _PLACEHOLDER_MARKERS)


def validate_production_settings(
    env: str,
    secret_key: str,
    payout_key: str,
    allowed_origins: list[str],
    has_razorpay: bool = False,
    razorpay_webhook_secret: str = "",
    razorpay_key_id: str = "",
    payment_test_mode_only: bool = False,
) -> None:
    """Fail fast at startup when production security settings are missing, short, or placeholders."""
    if env != "production":
        return

    errors: list[str] = []
    if is_placeholder_secret(secret_key) or len(secret_key.strip()) < 32:
        errors.append("UZHAVAN_SECRET_KEY must be set to a non-placeholder value of at least 32 characters in production.")
    if is_placeholder_secret(payout_key) or len(payout_key.strip()) < 32:
        errors.append("UZHAVAN_PAYOUT_KEY must be set to a non-placeholder value of at least 32 characters in production.")
    if not allowed_origins or any(o == "*" for o in allowed_origins):
        errors.append("ALLOWED_ORIGINS must be configured with explicit origins (not empty or '*') in production.")
    if has_razorpay and is_placeholder_secret(razorpay_webhook_secret):
        errors.append("RAZORPAY_WEBHOOK_SECRET must be configured when Razorpay is enabled in production.")
    if payment_test_mode_only and razorpay_key_id.strip() and not razorpay_key_id.strip().startswith("rzp_test_"):
        errors.append("Live Razorpay keys are disabled when PAYMENT_TEST_MODE_ONLY=true; use an rzp_test_* key or leave Razorpay empty for sandbox test mode.")

    if errors:
        raise RuntimeError("Invalid production configuration:\n- " + "\n- ".join(errors))


APP_ENV: str = os.getenv("UZHAVAN_ENV", "development").strip().lower()
DEMO_MODE: bool = APP_ENV == "development"
ALLOWED_ORIGINS: list[str] = [
    o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()
]
_render_ext_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
if not ALLOWED_ORIGINS and _render_ext_url.startswith("https://"):
    ALLOWED_ORIGINS = [_render_ext_url]

_raw_secret_key: str = os.getenv("UZHAVAN_SECRET_KEY", "").strip()
_raw_payout_key: str = os.getenv("UZHAVAN_PAYOUT_KEY", "").strip()

RAZORPAY_KEY_ID: str = os.getenv("RAZORPAY_KEY_ID", "").strip()
RAZORPAY_KEY_SECRET: str = os.getenv("RAZORPAY_KEY_SECRET", "").strip()
RAZORPAY_WEBHOOK_SECRET: str = os.getenv("RAZORPAY_WEBHOOK_SECRET", "").strip()
PAYMENT_TEST_MODE_ONLY: bool = os.getenv("PAYMENT_TEST_MODE_ONLY", "false").strip().lower() in ("1", "true", "yes")
HAS_RAZORPAY: bool = bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET)
PAYMENT_GATEWAY_MODE: str = "razorpay" if HAS_RAZORPAY else "sandbox"

validate_production_settings(
    APP_ENV,
    _raw_secret_key,
    _raw_payout_key,
    ALLOWED_ORIGINS,
    has_razorpay=HAS_RAZORPAY,
    razorpay_webhook_secret=RAZORPAY_WEBHOOK_SECRET,
    razorpay_key_id=RAZORPAY_KEY_ID,
    payment_test_mode_only=PAYMENT_TEST_MODE_ONLY,
)

# Never derive signing or encryption keys from a placeholder value.
SECRET_KEY: str = (
    _raw_secret_key
    if not is_placeholder_secret(_raw_secret_key)
    else secrets.token_urlsafe(32)
)
PAYOUT_ENCRYPTION_KEY: str = (
    _raw_payout_key
    if not is_placeholder_secret(_raw_payout_key)
    else secrets.token_urlsafe(32)
)

DB_PATH: Path = Path(
    os.getenv("UZHAVAN_DB_PATH") or os.getenv("DB_PATH") or str(BASE_DIR / "uzhavanconnect.db")
)
STATIC_DIR: Path = BASE_DIR / "frontend" / "static"
AUDIO_DIR: Path = STATIC_DIR / "audio"
UPLOAD_DIR: Path = Path(
    os.getenv("UZHAVAN_UPLOAD_DIR") or os.getenv("UPLOAD_DIR") or str(BASE_DIR / "uploads")
)

AGGREGATION_WINDOW_MINUTES: int = int(os.getenv("AGGREGATION_WINDOW_MINUTES", "120"))
DEFAULT_GROUP_MIN_KG: float = float(os.getenv("DEFAULT_GROUP_MIN_KG", "10.0"))
FARMER_REGISTRATION_FEE_INR: float = float(os.getenv("FARMER_REGISTRATION_FEE_INR", "50.0"))
PLATFORM_COMMISSION_PCT: float = float(os.getenv("PLATFORM_COMMISSION_PCT", "5.0"))

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
HAS_EXTERNAL_LLM: bool = bool(GEMINI_API_KEY or OPENAI_API_KEY)

TELEPHONY_SECRET: str = os.getenv("TELEPHONY_SECRET", "").strip()


def is_demo_mode() -> bool:
    return APP_ENV == "development"


def is_sandbox_payment_allowed() -> bool:
    return is_demo_mode() or (PAYMENT_TEST_MODE_ONLY and not HAS_RAZORPAY)
