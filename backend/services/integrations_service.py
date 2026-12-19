"""External integrations: GitHub (Copilot connect + push-to-GitHub) and Supabase.

GitHub push uses the REST API only (no git binary needed server-side):
create repo → upload blobs → create tree → initial commit → set main ref.
Copilot connect supports the OAuth device flow (needs GITHUB_OAUTH_CLIENT_ID
from backend/.env) or pasting a token manually.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

GITHUB_API = "https://api.github.com"


def _request(method, url, token=None, body=None, timeout=60):
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "Szam-Builder"}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return response.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="ignore")
        try:
            parsed = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            parsed = {"message": raw[:300]}
        return error.code, parsed
    except (urllib.error.URLError, TimeoutError) as error:
        return 0, {"message": f"Network error: {error}"}


# ---------------------------------------------------------------- GitHub user
def validate_github_token(token):
    """Return {'ok': bool, 'login': str, 'message': str}."""
    if not token or not token.strip():
        return {"ok": False, "login": "", "message": "No token provided."}
    status, data = _request("GET", f"{GITHUB_API}/user", token=token.strip())
    if status == 200 and data.get("login"):
        return {"ok": True, "login": data["login"], "message": f"Connected as @{data['login']}"}
    return {"ok": False, "login": "",
            "message": (data.get("message") or "Token rejected by GitHub.")}


# ------------------------------------------------------------- Copilot device flow
def copilot_device_start(client_id, scope="read:user"):
    """Step 1 of the OAuth device flow. Returns GitHub's device payload."""
    form = urllib.parse.urlencode({"client_id": client_id, "scope": scope}).encode()
    req = urllib.request.Request(
        "https://github.com/login/device/code", data=form, method="POST",
        headers={"Accept": "application/json", "User-Agent": "Szam-Copilot-Connect"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="ignore")
        return {"error": f"HTTP {error.code}", "error_description": body[:300]}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        return {"error": "network", "error_description": str(error)}


def copilot_device_poll(client_id, device_code):
    """Step 2: poll until the user authorises. Returns (status, token_or_message).

    status: 'pending' | 'slow_down' | 'expired' | 'authorized' | 'error'
    """
    form = urllib.parse.urlencode({
        "client_id": client_id,
        "device_code": device_code,
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
    }).encode()
    req = urllib.request.Request(
        "https://github.com/login/oauth/access_token", data=form, method="POST",
        headers={"Accept": "application/json", "User-Agent": "Szam-Copilot-Connect"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        return "error", str(error)
    if data.get("access_token"):
        return "authorized", data["access_token"]
    err = data.get("error", "")
    if err in ("authorization_pending",):
        return "pending", "Waiting for you to authorise on GitHub…"
    if err == "slow_down":
        return "slow_down", "GitHub asked us to slow down — poll again shortly."
    if err in ("expired_token", "access_denied"):
        return "expired", data.get("error_description") or "The code expired or was denied."
    return "error", data.get("error_description") or err or "Unknown GitHub error."


# ---------------------------------------------------------------- Supabase
def test_supabase(url, anon_key):
    url = (url or "").strip().rstrip("/")
    if not url or not anon_key:
        return {"ok": False, "message": "Supabase URL and anon key are both required."}
    req = urllib.request.Request(
        f"{url}/rest/v1/", method="GET",
        headers={"apikey": anon_key, "Authorization": f"Bearer {anon_key}",
                 "User-Agent": "Szam-Supabase-Connect"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            response.read()
        return {"ok": True, "message": "Supabase project reachable — connection works."}
    except urllib.error.HTTPError as error:
        if error.code in (400, 401, 403, 404):
            return {"ok": False,
                    "message": f"Supabase responded HTTP {error.code}. Check the URL and anon key."}
        return {"ok": False, "message": f"Supabase responded HTTP {error.code}."}
    except (urllib.error.URLError, TimeoutError) as error:
        return {"ok": False, "message": f"Could not reach {url}: {error}"}


# ---------------------------------------------------------------- GitHub push
def _slugify_repo_name(name, fallback):
    cleaned = "".join(c if c.isalnum() or c in "-_" else "-" for c in (name or "").strip())
    cleaned = cleaned.strip("-")[:60] or fallback
    return cleaned


def push_project_to_github(token, repo_name, files: dict, private=False):
    """Create (or reuse) a GitHub repo and commit `files` to main via the API.

    Returns {'ok', 'repo_url', 'full_name', 'message'}.
    """
    validation = validate_github_token(token)
    if not validation["ok"]:
        return {"ok": False, "message": f"GitHub token invalid: {validation['message']}"}
    login = validation["login"]
    repo_name = _slugify_repo_name(repo_name, "szam-app")
    full_name = f"{login}/{repo_name}"

    # Create repo (or confirm it already exists and belongs to the user).
    status, data = _request("POST", f"{GITHUB_API}/user/repos", token=token, body={
        "name": repo_name, "private": bool(private),
        "description": "Generated with Szam — AI App Builder",
        "auto_init": False,
    })
    if status not in (201, 422):
        return {"ok": False,
                "message": f"Could not create repo (HTTP {status}): {data.get('message', '')}"}
    if status == 422:
        check_status, check = _request("GET", f"{GITHUB_API}/repos/{full_name}", token=token)
        if check_status != 200:
            return {"ok": False,
                    "message": f"Repo {full_name} already exists but is not accessible with this token."}

    # Blobs + tree
    tree_entries = []
    for path, content in files.items():
        b_status, blob = _request("POST", f"{GITHUB_API}/repos/{full_name}/git/blobs",
                                  token=token, body={"content": content, "encoding": "utf-8"})
        if b_status not in (200, 201) or not blob.get("sha"):
            return {"ok": False, "message": f"Failed to upload {path} (HTTP {b_status})."}
        tree_entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})

    t_status, tree = _request("POST", f"{GITHUB_API}/repos/{full_name}/git/trees",
                              token=token, body={"tree": tree_entries})
    if t_status not in (200, 201) or not tree.get("sha"):
        return {"ok": False, "message": f"Failed to create tree (HTTP {t_status})."}

    c_status, commit = _request("POST", f"{GITHUB_API}/repos/{full_name}/git/commits",
                                token=token, body={
                                    "message": "Generated with Szam — AI App Builder",
                                    "tree": tree["sha"],
                                })
    if c_status not in (200, 201) or not commit.get("sha"):
        return {"ok": False, "message": f"Failed to create commit (HTTP {c_status})."}

    # Point main at the commit. Ref may already exist if repo was reused:
    # PATCH first, fall back to POST create. (Root commit has no parents, so
    # a reused repo is reset to this snapshot — Szam exports are snapshots.)
    ref_url = f"{GITHUB_API}/repos/{full_name}/git/refs/heads/main"
    r_status, _ = _request("PATCH", ref_url, token=token, body={"sha": commit["sha"], "force": True})
    if r_status not in (200, 201):
        r_status, _ = _request("POST", f"{GITHUB_API}/repos/{full_name}/git/refs",
                               token=token, body={"ref": "refs/heads/main", "sha": commit["sha"]})
    if r_status not in (200, 201, 422):
        return {"ok": False, "message": f"Failed to set main branch (HTTP {r_status})."}

    return {"ok": True, "repo_url": f"https://github.com/{full_name}",
            "full_name": full_name, "message": f"Pushed to {full_name}"}
