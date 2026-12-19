"""Password hashing + signed bearer tokens (stdlib HMAC, no extra deps)."""

import base64
import hashlib
import hmac
import json
import secrets
import time

from flask import request
from werkzeug.security import generate_password_hash, check_password_hash

from config import SECRET_KEY, AUTH_REQUIRED, TOKEN_TTL_SECONDS
from services import project_store

LOCAL_USER_ID = "local"


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256:260000")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return check_password_hash(password_hash, password)
    except Exception:
        return False


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + padding).encode("ascii"))


def create_token(user: dict) -> str:
    payload = {
        "sub": user["id"],
        "email": user.get("email", ""),
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
        "jti": secrets.token_hex(8),
    }
    body = _b64encode(json.dumps(payload).encode("utf-8"))
    sig = hmac.new(SECRET_KEY.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest()
    return f"{body}.{_b64encode(sig)}"


def verify_token(token: str):
    try:
        body, sig = token.split(".", 1)
        expected = hmac.new(SECRET_KEY.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64encode(expected), sig):
            return None
        payload = json.loads(_b64decode(body).decode("utf-8"))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None


def get_current_user() -> dict:
    """Resolve the caller from Authorization: Bearer <token>.

    Falls back to the built-in single-user "local" account when AUTH_REQUIRED
    is off (the default for local development), so existing flows keep
    working without login while the full SaaS auth UI is available.
    """
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        payload = verify_token(header[7:].strip())
        if payload:
            user = project_store.get_user(payload["sub"])
            if user:
                return user
    if AUTH_REQUIRED:
        return None
    return project_store.get_user(LOCAL_USER_ID) or {
        "id": LOCAL_USER_ID, "email": "local@szam.dev", "name": "Local User",
        "plan": "free", "credits": 10**9,
    }


def require_user():
    user = get_current_user()
    return user


def public_user(user: dict) -> dict:
    if not user:
        return None
    return {
        "id": user["id"],
        "email": user.get("email", ""),
        "name": user.get("name", ""),
        "plan": user.get("plan", "free"),
        "credits": user.get("credits", 0),
        "created_at": user.get("created_at"),
    }
