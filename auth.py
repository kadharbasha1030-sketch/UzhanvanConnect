"""Authentication, password hashing, and 4-role access control."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException, Header, status

from . import config
from .database import read_db


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt, expected_hex = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def create_access_token(user_id: str, role: str, ttl_seconds: int = 86_400) -> str:
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=")
    payload_data = {
        "sub": user_id,
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + ttl_seconds,
    }
    payload = base64.urlsafe_b64encode(json.dumps(payload_data).encode()).rstrip(b"=")
    signing_input = header + b"." + payload
    sig = hmac.new(config.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=")
    return f"{header.decode()}.{payload.decode()}.{sig_b64.decode()}"


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid token structure")
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
        expected_sig = hmac.new(config.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).rstrip(b"=").decode()
        if not hmac.compare_digest(sig_b64, expected_b64):
            raise ValueError("Invalid token signature")
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
        if payload.get("exp", 0) < int(time.time()):
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired authentication token: {exc}",
        ) from exc


def attach_role_profile(conn, user_dict: dict[str, Any]) -> dict[str, Any]:
    user_id = user_dict["id"]
    role = user_dict["role"]
    if role == "farmer":
        fp = conn.execute("SELECT * FROM farmer_profiles WHERE user_id = ?", (user_id,)).fetchone()
        user_dict["farmer_profile"] = dict(fp) if fp else None
    elif role == "consumer":
        cp = conn.execute("SELECT * FROM consumer_profiles WHERE user_id = ?", (user_id,)).fetchone()
        user_dict["consumer_profile"] = dict(cp) if cp else None
    elif role == "delivery_partner":
        dp = conn.execute("SELECT * FROM delivery_partner_profiles WHERE user_id = ?", (user_id,)).fetchone()
        user_dict["delivery_partner_profile"] = dict(dp) if dp else None
    return user_dict


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required (Bearer token missing).",
        )
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    user_id = payload.get("sub")
    with read_db() as conn:
        user = conn.execute(
            "SELECT id, email, phone, role, full_name, preferred_language, is_active, mic_consent, location_consent, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not user or not user["is_active"]:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account inactive or not found.")
        return attach_role_profile(conn, dict(user))


def require_role(*roles: str):
    def _checker(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if user["role"] not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access restricted to roles: {', '.join(roles)}",
            )
        return user
    return _checker


def require_approved_farmer(user: dict[str, Any] = Depends(require_role("farmer"))) -> dict[str, Any]:
    fp = user.get("farmer_profile")
    if not fp:
        raise HTTPException(status_code=400, detail="Farmer profile missing.")
    if not (fp["is_verified"] and fp.get("approval_status") == "approved" and fp.get("registration_fee_paid")):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Farmer account not yet active (approval={fp.get('approval_status')}, "
                f"₹50 registration fee={fp.get('registration_fee_status')}). Complete ₹50 registration payment and await Admin approval."
            ),
        )
    return user


def require_approved_delivery_partner(user: dict[str, Any] = Depends(require_role("delivery_partner"))) -> dict[str, Any]:
    dp = user.get("delivery_partner_profile")
    if not dp:
        raise HTTPException(status_code=400, detail="Delivery partner profile missing.")
    if dp.get("approval_status") != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Delivery partner account is '{dp.get('approval_status')}'. Admin approval is required before accepting assignments.",
        )
    return user
