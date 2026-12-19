from flask import Blueprint, request, jsonify

from services import project_store
from services.auth_service import (
    hash_password, verify_password, create_token, public_user, get_current_user,
)

auth_bp = Blueprint("auth", __name__)


def _token_response(user, status=200):
    return jsonify({
        "success": True,
        "token": create_token(user),
        "user": public_user(user),
    }), status


@auth_bp.post("/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    name = (data.get("name") or "").strip()
    password = data.get("password") or ""

    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"success": False, "message": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"success": False, "message": "Password must be at least 6 characters."}), 400
    if project_store.get_user_by_email(email):
        return jsonify({"success": False, "message": "An account with this email already exists. Try logging in."}), 409

    user = project_store.create_user(email, name or email.split("@")[0], hash_password(password))
    project_store.record_usage(user["id"], "signup_bonus", user["credits"], detail="Welcome credits")
    return _token_response(user, status=201)


@auth_bp.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    user = project_store.get_user_by_email(email) if email else None
    if not user or not user.get("password_hash") or not verify_password(password, user["password_hash"]):
        return jsonify({"success": False, "message": "Invalid email or password."}), 401
    return _token_response(user)


@auth_bp.get("/auth/me")
def me():
    user = get_current_user()
    if user is None:
        return jsonify({"success": False, "message": "Not logged in."}), 401
    return jsonify({"success": True, "user": public_user(user),
                    "is_local": user["id"] == "local"})


@auth_bp.post("/auth/logout")
def logout():
    # Stateless signed tokens: the client simply discards its token.
    return jsonify({"success": True, "message": "Logged out."})
