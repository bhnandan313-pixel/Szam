""" symmetric encryption for stored API keys / tokens.

Uses Fernet (AES) from the `cryptography` package when available, with a
stdlib-only XOR-keystream fallback so the app runs even before
`pip install -r requirements.txt` has fetched it. Either way, plaintext
keys are never written to the database.
"""

import base64
import hashlib

from config import SECRET_KEY

try:
    from cryptography.fernet import Fernet
    _HAS_FERNET = True
except Exception:  # pragma: no cover
    _HAS_FERNET = False


def _fernet_key() -> bytes:
    raw = hashlib.pbkdf2_hmac(
        "sha256", SECRET_KEY.encode("utf-8"), b"szam-keys-v1", 200_000, dklen=32
    )
    return base64.urlsafe_b64encode(raw)


def _keystream(length: int) -> bytes:
    out = b""
    counter = 0
    while len(out) < length:
        out += hashlib.sha256(f"{SECRET_KEY}:{counter}".encode("utf-8")).digest()
        counter += 1
    return out[:length]


def encrypt(plaintext: str) -> str:
    if not plaintext:
        return ""
    if _HAS_FERNET:
        token = Fernet(_fernet_key()).encrypt(plaintext.encode("utf-8")).decode("ascii")
        return "fernet:" + token
    data = plaintext.encode("utf-8")
    stream = _keystream(len(data))
    cipher = bytes(b ^ s for b, s in zip(data, stream))
    return "xor1:" + base64.urlsafe_b64encode(cipher).decode("ascii")


def decrypt(stored: str) -> str:
    if not stored:
        return ""
    try:
        if stored.startswith("fernet:") and _HAS_FERNET:
            return Fernet(_fernet_key()).decrypt(stored[7:].encode("ascii")).decode("utf-8")
        if stored.startswith("xor1:"):
            cipher = base64.urlsafe_b64decode(stored[5:].encode("ascii"))
            stream = _keystream(len(cipher))
            return bytes(b ^ s for b, s in zip(cipher, stream)).decode("utf-8")
    except Exception:
        return ""
    # Legacy/plaintext values (should not exist) pass through.
    return stored


def mask_secret(secret: str) -> str:
    if not secret:
        return ""
    if len(secret) <= 4:
        return "••••"
    return "••••••••" + secret[-4:]
