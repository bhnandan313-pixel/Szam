import json
import os
import urllib.request
import urllib.error
from dotenv import load_dotenv

load_dotenv()


class LLMError(Exception):
    pass


PROVIDER_CONFIGS = {
    "deepseek": {
        "url": "https://api.deepseek.com/chat/completions",
        "default_model": "deepseek-chat",
        "key_env": "DEEPSEEK_API_KEY",
        "model_env": "DEEPSEEK_MODEL",
    },
    "groq": {
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "default_model": "llama-3.3-70b-versatile",
        "key_env": "GROQ_API_KEY",
        "model_env": "GROQ_MODEL",
    },
    "gemini": {
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "default_model": "gemini-2.0-flash",
        "key_env": "GEMINI_API_KEY",
        "model_env": "GEMINI_MODEL",
    },
    "openrouter": {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "default_model": "meta-llama/llama-3.3-70b-instruct:free",
        "key_env": "OPENROUTER_API_KEY",
        "model_env": "OPENROUTER_MODEL",
    },
    "openai": {
        "url": "https://api.openai.com/v1/chat/completions",
        "default_model": "gpt-4o-mini",
        "key_env": "OPENAI_API_KEY",
        "model_env": "OPENAI_MODEL",
    },
    "ollama": {
        "url": "http://localhost:11434/v1/chat/completions",
        "default_model": "llama3.2",
        "key_env": None,
        "model_env": "OLLAMA_MODEL",
    },
    # GitHub Copilot: the "api_key" is a GitHub OAuth/PAT token with Copilot
    # access. We exchange it for a short-lived Copilot token at runtime
    # (see _copilot_chat). Connect it from Settings → Integrations.
    "copilot": {
        "url": "https://api.githubcopilot.com/chat/completions",
        "default_model": "gpt-4o-mini",
        "key_env": "COPILOT_TOKEN",
        "model_env": "COPILOT_MODEL",
    },
}


def get_active_provider():
    configured = os.getenv("LLM_PROVIDER", "").lower().strip()
    if configured and configured in PROVIDER_CONFIGS:
        return configured

    # Auto-detect from available API keys
    for prov in ["deepseek", "groq", "gemini", "openrouter", "openai"]:
        key_var = PROVIDER_CONFIGS[prov]["key_env"]
        if key_var and os.getenv(key_var, "").strip():
            return prov

    return "deepseek"


def llm_chat(system_prompt: str, user_prompt: str, provider: str = None,
             api_key: str = None, model: str = None, max_tokens: int = None) -> str:
    prov = (provider or get_active_provider()).lower()
    config = PROVIDER_CONFIGS.get(prov)

    if not config:
        raise LLMError(f"Unknown LLM provider: '{prov}'. Supported: {list(PROVIDER_CONFIGS.keys())}")

    if prov == "copilot":
        gh_token = (api_key or os.getenv("COPILOT_TOKEN", "") or os.getenv("GITHUB_TOKEN", "")).strip()
        if not gh_token:
            raise LLMError(
                "Missing GitHub token for Copilot. Connect Copilot in Settings "
                "(paste a GitHub token with Copilot access) or add it as your "
                "'copilot' API key."
            )
        return _copilot_chat(system_prompt, user_prompt, gh_token,
                             model or os.getenv(config["model_env"], config["default_model"]),
                             max_tokens)

    api_key = (api_key or "").strip()
    if not api_key and config["key_env"]:
        api_key = os.getenv(config["key_env"], "").strip()
        if not api_key:
            raise LLMError(
                f"Missing API key for {prov.upper()}. Please add {config['key_env']}=your_key in your .env file."
            )

    model = (model or "").strip() or os.getenv(config["model_env"], config["default_model"])
    url = config["url"]

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.2
    }
    if max_tokens:
        payload["max_tokens"] = max_tokens

    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(url, data=data, method="POST", headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            response_data = json.loads(response.read().decode("utf-8"))

        choices = response_data.get("choices", [])
        if not choices:
            raise LLMError(f"{prov.upper()} returned an empty choice list.")

        return choices[0]["message"]["content"]

    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="ignore")
        if error.code == 402:
            raise LLMError(
                f"{prov.upper()} error 402 (Insufficient Balance): Your account has no funds. "
                f"Please top up at {prov} platform or switch to a free Groq or Gemini key in .env"
            ) from error
        if error.code == 401:
            raise LLMError(
                f"{prov.upper()} error 401 (Unauthorized): Invalid API key in {config['key_env']}."
            ) from error
        raise LLMError(f"{prov.upper()} HTTP error {error.code}: {body}") from error

    except urllib.error.URLError as error:
        raise LLMError(f"Could not connect to {prov.upper()}: {error.reason}") from error

    except TimeoutError as error:
        raise LLMError(f"{prov.upper()} request timed out.") from error

    except (KeyError, json.JSONDecodeError) as error:
        raise LLMError(f"Invalid JSON received from {prov.upper()}.") from error


def _copilot_chat(system_prompt, user_prompt, gh_token, model, max_tokens=None):
    """Exchange a GitHub token for a Copilot token, then chat (OpenAI-compatible)."""
    token_url = "https://api.githubcopilot.com/copilot_internal/v2/token"
    token_req = urllib.request.Request(
        token_url, method="GET",
        headers={
            "Authorization": f"token {gh_token}",
            "Accept": "application/json",
            "Editor-Version": "vscode/1.85.0",
            "User-Agent": "Szam-Copilot-Connect",
        },
    )
    try:
        with urllib.request.urlopen(token_req, timeout=60) as response:
            token_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="ignore")
        raise LLMError(
            f"Copilot token exchange failed (HTTP {error.code}). Make sure the "
            f"GitHub account has an active Copilot subscription. {body[:200]}"
        ) from error
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise LLMError(f"Could not reach GitHub Copilot: {error}") from error

    copilot_token = token_data.get("token", "")
    api_base = (token_data.get("endpoints") or {}).get("api", "https://api.githubcopilot.com")
    if not copilot_token:
        raise LLMError("Copilot token exchange returned no token (no active Copilot subscription?).")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }
    if max_tokens:
        payload["max_tokens"] = max_tokens
    req = urllib.request.Request(
        f"{api_base.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {copilot_token}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8"))
        choices = data.get("choices", [])
        if not choices:
            raise LLMError("Copilot returned an empty choice list.")
        return choices[0]["message"]["content"]
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="ignore")
        raise LLMError(f"Copilot HTTP error {error.code}: {body[:300]}") from error
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as error:
        raise LLMError(f"Copilot request failed: {error}") from error


def test_provider(provider: str, api_key: str = None, model: str = None) -> dict:
    """Tiny live ping used by Settings → Test buttons. Never raises."""
    import time as _time
    started = _time.time()
    try:
        reply = llm_chat("Reply with: OK", "ping", provider=provider,
                         api_key=api_key, model=model, max_tokens=16)
        return {"ok": True, "message": (reply or "").strip()[:120] or "OK",
                "latency_ms": int((_time.time() - started) * 1000)}
    except LLMError as error:
        return {"ok": False, "message": str(error),
                "latency_ms": int((_time.time() - started) * 1000)}
    except Exception as error:  # defensive: settings UI must never 500 on a bad key
        return {"ok": False, "message": str(error),
                "latency_ms": int((_time.time() - started) * 1000)}


# For backwards compatibility with existing imports
def deepseek_chat(system_prompt: str, user_prompt: str) -> str:
    return llm_chat(system_prompt, user_prompt)