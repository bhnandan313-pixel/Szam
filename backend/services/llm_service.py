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


def llm_chat(system_prompt: str, user_prompt: str, provider: str = None) -> str:
    prov = (provider or get_active_provider()).lower()
    config = PROVIDER_CONFIGS.get(prov)

    if not config:
        raise LLMError(f"Unknown LLM provider: '{prov}'. Supported: {list(PROVIDER_CONFIGS.keys())}")

    api_key = ""
    if config["key_env"]:
        api_key = os.getenv(config["key_env"], "").strip()
        if not api_key:
            raise LLMError(
                f"Missing API key for {prov.upper()}. Please add {config['key_env']}=your_key in your .env file."
            )

    model = os.getenv(config["model_env"], config["default_model"])
    url = config["url"]

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.2
    }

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


# For backwards compatibility with existing imports
def deepseek_chat(system_prompt: str, user_prompt: str) -> str:
    return llm_chat(system_prompt, user_prompt)