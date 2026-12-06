"""Cryptographic helpers: Fernet encryption (with v1$ legacy decrypt), secret migration, and secure OTPs."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

from cryptography.fernet import Fernet, InvalidToken

from . import config


def _master_secret_bytes() -> bytes:
    return (config.PAYOUT_ENCRYPTION_KEY or config.SECRET_KEY).encode("utf-8")


def _derive_fernet_key() -> bytes:
    digest = hashlib.sha256(b"uzhavan_payout_v2_fernet:" + _master_secret_bytes()).digest()
    return base64.urlsafe_b64encode(digest)


def _derive_v1_keys() -> tuple[bytes, bytes]:
    master = _master_secret_bytes()
    enc_key = hashlib.sha256(b"uzhavan_payout_enc:" + master).digest()
    mac_key = hashlib.sha256(b"uzhavan_payout_mac:" + master).digest()
    return enc_key, mac_key


def _v1_keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = []
    counter = 0
    while sum(len(b) for b in blocks) < length:
        blk = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest()
        blocks.append(blk)
        counter += 1
    return b"".join(blocks)[:length]


def encrypt_secret(plaintext: str) -> str:
    """Encrypt sensitive payout account / UPI identifiers using Fernet (v2$)."""
    text = (plaintext or "").strip()
    if not text:
        return ""
    f = Fernet(_derive_fernet_key())
    token = f.encrypt(text.encode("utf-8")).decode("ascii")
    return "v2$" + token


def _decrypt_v1(token: str) -> str:
    raw = base64.urlsafe_b64decode(token[3:].encode("ascii"))
    nonce, tag, ct = raw[:16], raw[16:48], raw[48:]
    enc_key, mac_key = _derive_v1_keys()
    expected_tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Payout secret integrity verification failed.")
    ks = _v1_keystream(enc_key, nonce, len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, ks))
    return pt.decode("utf-8")


def decrypt_secret(token: str) -> str:
    """Decrypt and verify integrity of stored v2$ (Fernet) or legacy v1$ payout secrets."""
    if not token:
        return ""
    if token.startswith("v2$"):
        try:
            f = Fernet(_derive_fernet_key())
            return f.decrypt(token[3:].encode("ascii")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Payout secret integrity verification failed.") from exc
    if token.startswith("v1$"):
        return _decrypt_v1(token)
    return token


def migrate_secret_to_v2(token: str) -> tuple[str, bool]:
    """Re-encrypt legacy v1$ payout secret tokens to v2$ Fernet. Returns (new_token, migrated)."""
    if not token or token.startswith("v2$"):
        return token, False
    if token.startswith("v1$"):
        plaintext = _decrypt_v1(token)
        return encrypt_secret(plaintext), True
    return encrypt_secret(token), True


def mask_account(account_number: str) -> str:
    digits = "".join(ch for ch in (account_number or "") if ch.isdigit())
    if len(digits) <= 4:
        return "****" + digits
    return "****" + digits[-4:]


def mask_upi(upi_id: str) -> str:
    s = (upi_id or "").strip()
    if "@" not in s:
        return "***"
    local, dom = s.split("@", 1)
    if len(local) <= 2:
        return f"{local[0]}***@{dom}"
    return f"{local[:2]}***{local[-1]}@{dom}"


def generate_delivery_otp() -> str:
    """Generate a cryptographically random 6-digit delivery verification OTP."""
    return f"{secrets.randbelow(900000) + 100000}"


def hash_otp(otp: str, salt: str) -> str:
    return hmac.new(
        config.SECRET_KEY.encode("utf-8"),
        f"{salt}:{otp.strip()}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_otp(otp: str, salt: str, expected_hash: str) -> bool:
    if not otp or not expected_hash:
        return False
    actual = hash_otp(otp, salt)
    return hmac.compare_digest(actual, expected_hash)
