import threading
import time
from flask import Blueprint, request, jsonify

from agents.orchestrator import Orchestrator


agent_bp = Blueprint(
    "agents",
    __name__
)

orchestrator = Orchestrator()

# In-memory dictionary tracking execution state per project_id
tasks_lock = threading.Lock()
agent_tasks = {}


def _execute_orchestrator(project_id: str, prompt: str, max_iterations: int = 3):
    def on_status_change(agent_name: str, status: str, message: str = ""):
        with tasks_lock:
            if project_id in agent_tasks:
                agent_tasks[project_id]["agents"][agent_name] = status
                agent_tasks[project_id]["agent_messages"][agent_name] = message
                agent_tasks[project_id]["updated_at"] = time.time()

    try:
        result = orchestrator.run(
            project_id=project_id,
            prompt=prompt,
            max_iterations=max_iterations,
            status_callback=on_status_change
        )

        with tasks_lock:
            if project_id in agent_tasks:
                agent_tasks[project_id]["status"] = "completed" if result.get("success") else "failed"
                agent_tasks[project_id]["result"] = result
                if result.get("warning"):
                    agent_tasks[project_id]["warning"] = result.get("warning")
                agent_tasks[project_id]["updated_at"] = time.time()

    except Exception as error:
        with tasks_lock:
            if project_id in agent_tasks:
                agent_tasks[project_id]["status"] = "error"
                agent_tasks[project_id]["error"] = str(error)
                agent_tasks[project_id]["agents"] = {
                    "planner": "error",
                    "coder": "error",
                    "reviewer": "error",
                    "tester": "error"
                }
                agent_tasks[project_id]["updated_at"] = time.time()


@agent_bp.post("/agent/run")
def run_agent():
    data = request.get_json(silent=True) or {}

    project_id = data.get("project_id")
    prompt = data.get("prompt")
    run_async = data.get("async", True)

    if not project_id or not prompt:
        return jsonify({
            "success": False,
            "message": "project_id and prompt are required"
        }), 400

    # Initialize task status
    with tasks_lock:
        agent_tasks[project_id] = {
            "status": "running",
            "project_id": project_id,
            "prompt": prompt,
            "agents": {
                "planner": "waiting",
                "coder": "waiting",
                "reviewer": "waiting",
                "tester": "waiting"
            },
            "agent_messages": {
                "planner": "Starting up...",
                "coder": "Waiting...",
                "reviewer": "Waiting...",
                "tester": "Waiting..."
            },
            "result": None,
            "error": None,
            "created_at": time.time(),
            "updated_at": time.time()
        }

    if run_async:
        # Launch orchestrator in daemon background thread
        thread = threading.Thread(
            target=_execute_orchestrator,
            args=(project_id, prompt, 3),
            daemon=True
        )
        thread.start()

        return jsonify({
            "success": True,
            "status": "running",
            "project_id": project_id,
            "message": "Agent execution started in background"
        }), 202

    # If synchronous execution was explicitly requested:
    _execute_orchestrator(project_id, prompt, 3)
    task = agent_tasks.get(project_id, {})
    return jsonify(task.get("result") or {"success": False, "message": task.get("error", "Execution failed")})


@agent_bp.get("/agent/status/<project_id>")
def agent_status(project_id):
    with tasks_lock:
        task = agent_tasks.get(project_id)

    if not task:
        return jsonify({
            "success": True,
            "project_id": project_id,
            "status": "idle",
            "agents": {
                "planner": "waiting",
                "coder": "waiting",
                "reviewer": "waiting",
                "tester": "waiting"
            },
            "agent_messages": {
                "planner": "Ready",
                "coder": "Ready",
                "reviewer": "Ready",
                "tester": "Ready"
            }
        })

    return jsonify({
        "success": True,
        "project_id": project_id,
        "status": task.get("status"),
        "agents": task.get("agents"),
        "agent_messages": task.get("agent_messages"),
        "result": task.get("result"),
        "error": task.get("error"),
        "warning": task.get("warning")
    })