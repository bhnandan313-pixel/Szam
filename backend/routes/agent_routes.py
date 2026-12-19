import threading
import time
import uuid

from flask import Blueprint, request, jsonify

from agents.orchestrator import Orchestrator
from config import GENERATION_COST
from services import project_store
from services.auth_service import get_current_user, LOCAL_USER_ID
from services.crypto_service import decrypt

agent_bp = Blueprint("agents", __name__)

orchestrator = Orchestrator()

# In-memory live status per project (polling); durable chat history lives in
# the SQLite store so it survives restarts.
tasks_lock = threading.Lock()
agent_tasks = {}

AGENT_KEYS = ["planner", "coder", "reviewer", "tester"]


def _blank_agents(message="Waiting..."):
    def blank():
        return {key: "waiting" for key in AGENT_KEYS}
    agents = blank()
    return agents, {key: message for key in AGENT_KEYS}


def _resolve_overrides(user):
    """Per-user BYOK: the user's default stored key (decrypted) wins over env."""
    if not user:
        return None
    stored = project_store.get_default_key(user["id"])
    if not stored:
        return None
    api_key = decrypt(stored.get("key_enc", ""))
    overrides = {"provider": stored["provider"]}
    if api_key:
        overrides["api_key"] = api_key
    if stored.get("model"):
        overrides["model"] = stored["model"]
    return overrides


def _can_access(user, project):
    return project["user_id"] == user["id"] or project["user_id"] == LOCAL_USER_ID


def _execute_orchestrator(project_id: str, prompt: str, max_iterations: int = 3,
                          llm_overrides: dict = None, charge_user_id: str = None):
    events = []

    def on_status_change(agent_name: str, status: str, message: str = ""):
        events.append({"agent": agent_name, "status": status, "message": message, "at": time.time()})
        with tasks_lock:
            task = agent_tasks.get(project_id)
            if task:
                task["agents"][agent_name] = status
                task["agent_messages"][agent_name] = message
                task["events"] = list(events)
                task["updated_at"] = time.time()

    try:
        result = orchestrator.run(
            project_id=project_id,
            prompt=prompt,
            max_iterations=max_iterations,
            status_callback=on_status_change,
            llm_overrides=llm_overrides,
        )

        if result.get("success") and charge_user_id and charge_user_id != LOCAL_USER_ID:
            project_store.add_credits(
                charge_user_id, -GENERATION_COST,
                action="generation", project_id=project_id,
                detail=prompt[:80],
            )

        plan = result.get("plan") or {}
        plan_name = (plan.get("project_name") or "").strip()
        if plan_name:
            project_store.update_project(project_id, name=plan_name[:80])
        if result.get("preview_mode"):
            project_store.update_project(project_id, preview_mode=result["preview_mode"])

        if result.get("success"):
            summary = (
                f"Your app is ready! I planned it as “{plan.get('project_name', 'your app')}”, "
                f"generated the code ({result.get('code_source', 'template')} engine), "
                f"reviewed it, and built the preview"
                f" ({'real npm build' if result.get('preview_mode') == 'build' else 'lightweight preview'}). "
                "Ask me for changes anytime — for example “make it light themed” or “add a contact form”."
            )
            if result.get("warning"):
                summary += ("\n\nNote: no LLM key was available/funded, so I used the built-in "
                            "template engine. Add a free Groq/Gemini key in backend/.env for full AI generation.")
        else:
            detail = ""
            test = result.get("test") or {}
            if test.get("output"):
                detail = "\n\n" + str(test["output"])[-1500:]
            summary = ("I hit a problem while building this one." + detail +
                       "\n\nTry rephrasing your request, or check the Code tab for details.")

        project_store.add_message(project_id, "assistant", summary, steps=events)

        with tasks_lock:
            task = agent_tasks.get(project_id)
            if task:
                task["status"] = "completed" if result.get("success") else "failed"
                task["result"] = result
                task["events"] = list(events)
                if result.get("warning"):
                    task["warning"] = result["warning"]
                task["updated_at"] = time.time()

    except Exception as error:
        project_store.add_message(
            project_id, "assistant",
            f"Generation failed unexpectedly: {error}", steps=events,
        )
        with tasks_lock:
            task = agent_tasks.get(project_id)
            if task:
                task["status"] = "error"
                task["error"] = str(error)
                task["agents"] = {key: "error" for key in AGENT_KEYS}
                task["events"] = list(events)
                task["updated_at"] = time.time()


@agent_bp.post("/agent/run")
def run_agent():
    data = request.get_json(silent=True) or {}

    project_id = data.get("project_id")
    prompt = (data.get("prompt") or "").strip()
    run_async = data.get("async", True)

    if not prompt:
        return jsonify({"success": False, "message": "prompt is required"}), 400

    user = get_current_user()
    if user is None:
        return jsonify({"success": False, "message": "Login required to generate apps."}), 401

    is_real_user = user["id"] != LOCAL_USER_ID
    if is_real_user and int(user.get("credits", 0)) < GENERATION_COST:
        return jsonify({
            "success": False,
            "message": f"Not enough credits: this generation costs {GENERATION_COST}, you have {user.get('credits', 0)}. Upgrade on the Billing page.",
            "credits": user.get("credits", 0),
            "cost": GENERATION_COST,
        }), 402

    # Create the project on first prompt (Lovable-style: prompt first,
    # project appears automatically).
    if not project_id:
        project_id = uuid.uuid4().hex[:12]
        project_store.create_project(project_id, "Untitled Project", prompt, user_id=user["id"])
    else:
        existing = project_store.get_project(project_id)
        if existing is None or not _can_access(user, existing):
            return jsonify({"success": False, "message": "Project not found"}), 404

    llm_overrides = _resolve_overrides(user)
    charge_user_id = user["id"] if is_real_user else None

    project_store.add_message(project_id, "user", prompt)
    agents, agent_messages = _blank_agents("Starting up...")

    with tasks_lock:
        agent_tasks[project_id] = {
            "status": "running",
            "project_id": project_id,
            "prompt": prompt,
            "agents": agents,
            "agent_messages": agent_messages,
            "events": [],
            "result": None,
            "error": None,
            "created_at": time.time(),
            "updated_at": time.time(),
        }

    if run_async:
        thread = threading.Thread(
            target=_execute_orchestrator,
            args=(project_id, prompt, 3, llm_overrides, charge_user_id),
            daemon=True,
        )
        thread.start()
        return jsonify({
            "success": True,
            "status": "running",
            "project_id": project_id,
            "message": "Agent execution started in background",
        }), 202

    _execute_orchestrator(project_id, prompt, 3, llm_overrides, charge_user_id)
    with tasks_lock:
        task = agent_tasks.get(project_id, {})
    return jsonify(task.get("result") or {"success": False, "message": task.get("error", "Execution failed")})


@agent_bp.get("/agent/status/<project_id>")
def agent_status(project_id):
    with tasks_lock:
        task = agent_tasks.get(project_id)
        snapshot = dict(task) if task else None

    if not snapshot:
        agents, agent_messages = _blank_agents("Ready")
        return jsonify({
            "success": True,
            "project_id": project_id,
            "status": "idle",
            "agents": agents,
            "agent_messages": agent_messages,
            "events": [],
        })

    return jsonify({
        "success": True,
        "project_id": project_id,
        "status": snapshot.get("status"),
        "agents": snapshot.get("agents"),
        "agent_messages": snapshot.get("agent_messages"),
        "events": snapshot.get("events", []),
        "result": snapshot.get("result"),
        "error": snapshot.get("error"),
        "warning": snapshot.get("warning"),
    })
