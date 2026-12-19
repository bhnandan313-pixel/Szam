import secrets
import time

from flask import Blueprint, request, jsonify

from config import GITHUB_OAUTH_CLIENT_ID
from services import project_store
from services.auth_service import get_current_user
from services.crypto_service import encrypt, decrypt, mask_secret
from services.llm_service import test_provider
from services import integrations_service

settings_bp = Blueprint("settings", __name__)

SUPPORTED_PROVIDERS = ["deepseek", "groq", "gemini", "openrouter", "openai", "copilot", "ollama"]

# In-flight Copilot device-flow sessions: pending_id -> {device_code, expires_at}
_pending_device_flows = {}


def _require_user():
    user = get_current_user()
    if user is None:
        return None, (jsonify({"success": False, "message": "Login required."}), 401)
    return user, None


def _public_key(row):
    return {
        "id": row["id"], "provider": row["provider"], "label": row["label"],
        "hint": row["hint"], "model": row["model"], "is_default": row["is_default"],
        "created_at": row["created_at"], "updated_at": row["updated_at"],
    }


# ---------------------------------------------------------------- API keys
@settings_bp.get("/settings/keys")
def list_keys():
    user, error = _require_user()
    if error:
        return error
    keys = [_public_key(k) for k in project_store.list_user_keys(user["id"])]
    return jsonify({"success": True, "keys": keys, "providers": SUPPORTED_PROVIDERS})


@settings_bp.post("/settings/keys")
def add_key():
    user, error = _require_user()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    provider = (data.get("provider") or "").strip().lower()
    api_key = (data.get("api_key") or "").strip()
    model = (data.get("model") or "").strip()
    label = (data.get("label") or "").strip()

    if provider not in SUPPORTED_PROVIDERS:
        return jsonify({"success": False,
                        "message": f"Unsupported provider. Use one of: {', '.join(SUPPORTED_PROVIDERS)}"}), 400
    if provider != "ollama" and not api_key:
        return jsonify({"success": False, "message": "api_key is required for this provider."}), 400

    stored = project_store.upsert_user_key(
        user["id"], provider, encrypt(api_key),
        hint=mask_secret(api_key), model=model, label=label,
        make_default=bool(data.get("is_default")),
    )
    return jsonify({"success": True, "key": _public_key(stored)}), 201


@settings_bp.delete("/settings/keys/<key_id>")
def delete_key(key_id):
    user, error = _require_user()
    if error:
        return error
    if not project_store.delete_user_key(user["id"], key_id):
        return jsonify({"success": False, "message": "Key not found."}), 404
    return jsonify({"success": True, "message": "API key deleted."})


@settings_bp.put("/settings/keys/<key_id>/default")
def make_default_key(key_id):
    user, error = _require_user()
    if error:
        return error
    row = project_store.set_default_key(user["id"], key_id)
    if not row:
        return jsonify({"success": False, "message": "Key not found."}), 404
    return jsonify({"success": True, "key": _public_key(row)})


@settings_bp.post("/settings/keys/test")
def test_key():
    user, error = _require_user()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    provider = (data.get("provider") or "").strip().lower()
    if provider not in SUPPORTED_PROVIDERS:
        return jsonify({"success": False, "ok": False,
                        "message": f"Unsupported provider: {provider}"}), 400

    api_key = (data.get("api_key") or "").strip()
    model = (data.get("model") or "").strip()
    if not api_key:
        stored = project_store.get_key_by_provider(user["id"], provider)
        if stored:
            api_key = decrypt(stored.get("key_enc", ""))
            model = model or stored.get("model", "")

    result = test_provider(provider, api_key=api_key or None, model=model or None)
    return jsonify({"success": True, **result})


# ---------------------------------------------------------------- integrations
@settings_bp.get("/integrations")
def integrations_status():
    user, error = _require_user()
    if error:
        return error
    copilot_key = project_store.get_key_by_provider(user["id"], "copilot")
    github_key = project_store.get_key_by_provider(user["id"], "github")
    return jsonify({
        "success": True,
        "copilot": {
            "connected": copilot_key is not None,
            "hint": copilot_key["hint"] if copilot_key else "",
            "device_flow_available": bool(GITHUB_OAUTH_CLIENT_ID),
        },
        "github": {
            "connected": github_key is not None or copilot_key is not None,
            "hint": (github_key or copilot_key or {}).get("hint", "") if (github_key or copilot_key) else "",
            "via_copilot_token": github_key is None and copilot_key is not None,
        },
    })


def _store_github_like_key(user, provider, token, label):
    return project_store.upsert_user_key(
        user["id"], provider, encrypt(token),
        hint=mask_secret(token), model="", label=label, make_default=False,
    )


@settings_bp.post("/integrations/copilot/token")
def connect_copilot_token():
    user, error = _require_user()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    validation = integrations_service.validate_github_token(token)
    if not validation["ok"]:
        return jsonify({"success": False, "message": validation["message"]}), 400
    stored = _store_github_like_key(user, "copilot", token, "GitHub Copilot")
    # A Copilot GitHub token doubles as a GitHub API token for pushes.
    return jsonify({"success": True, "message": f"Copilot connected as @{validation['login']}",
                    "login": validation["login"], "key": _public_key(stored)})


@settings_bp.delete("/integrations/copilot")
def disconnect_copilot():
    user, error = _require_user()
    if error:
        return error
    stored = project_store.get_key_by_provider(user["id"], "copilot")
    if stored:
        project_store.delete_user_key(user["id"], stored["id"])
    return jsonify({"success": True, "message": "Copilot disconnected."})


@settings_bp.post("/integrations/github/token")
def connect_github_token():
    user, error = _require_user()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    validation = integrations_service.validate_github_token(token)
    if not validation["ok"]:
        return jsonify({"success": False, "message": validation["message"]}), 400
    _store_github_like_key(user, "github", token, "GitHub")
    return jsonify({"success": True, "message": f"GitHub connected as @{validation['login']}",
                    "login": validation["login"]})


@settings_bp.delete("/integrations/github")
def disconnect_github():
    user, error = _require_user()
    if error:
        return error
    stored = project_store.get_key_by_provider(user["id"], "github")
    if stored:
        project_store.delete_user_key(user["id"], stored["id"])
    return jsonify({"success": True, "message": "GitHub disconnected."})


@settings_bp.post("/integrations/copilot/device/start")
def copilot_device_start():
    user, error = _require_user()
    if error:
        return error
    if not GITHUB_OAUTH_CLIENT_ID:
        return jsonify({
            "success": False,
            "message": ("Device-flow connect needs a GitHub OAuth App: create one at "
                        "github.com/settings/developers, then set GITHUB_OAUTH_CLIENT_ID "
                        "in backend/.env and restart. Or paste a token instead."),
        }), 400
    data = integrations_service.copilot_device_start(GITHUB_OAUTH_CLIENT_ID)
    if data.get("error") or not data.get("device_code"):
        return jsonify({"success": False,
                        "message": data.get("error_description") or data.get("error") or "GitHub did not return a device code."}), 502
    pending_id = secrets.token_hex(12)
    _pending_device_flows[pending_id] = {
        "device_code": data["device_code"],
        "expires_at": time.time() + int(data.get("expires_in", 900)),
    }
    return jsonify({
        "success": True,
        "pending_id": pending_id,
        "user_code": data.get("user_code"),
        "verification_uri": data.get("verification_uri", "https://github.com/login/device"),
        "interval": max(2, int(data.get("interval", 5))),
        "expires_in": int(data.get("expires_in", 900)),
    })


@settings_bp.post("/integrations/copilot/device/poll")
def copilot_device_poll():
    user, error = _require_user()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    pending_id = data.get("pending_id") or ""
    session = _pending_device_flows.get(pending_id)
    if not session:
        return jsonify({"success": False, "status": "expired",
                        "message": "Device session expired. Start again."}), 400
    if time.time() > session["expires_at"]:
        _pending_device_flows.pop(pending_id, None)
        return jsonify({"success": False, "status": "expired",
                        "message": "The code expired. Start again."}), 400

    status, result = integrations_service.copilot_device_poll(
        GITHUB_OAUTH_CLIENT_ID, session["device_code"])
    if status == "authorized":
        _pending_device_flows.pop(pending_id, None)
        validation = integrations_service.validate_github_token(result)
        login = validation.get("login", "")
        _store_github_like_key(user, "copilot", result, "GitHub Copilot")
        return jsonify({"success": True, "status": "authorized",
                        "message": f"Copilot connected{f' as @{login}' if login else ''}!",
                        "login": login})
    if status == "pending":
        return jsonify({"success": True, "status": "pending", "message": result})
    if status == "slow_down":
        return jsonify({"success": True, "status": "slow_down", "message": result})
    _pending_device_flows.pop(pending_id, None)
    return jsonify({"success": False, "status": status, "message": result}), 400
