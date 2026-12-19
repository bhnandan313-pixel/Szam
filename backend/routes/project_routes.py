import io
import shutil
import uuid
import zipfile

from flask import Blueprint, jsonify, request, send_file

from config import WORKSPACE_DIR
from services import project_store
from services.file_service import FileService
from services.execution_service import ExecutionService
from agents import templates as template_engine

project_bp = Blueprint("projects", __name__)

TEMPLATES = [
    {"title": "🍔 Restaurant Website", "prompt": "Create a beautiful restaurant website with a menu, chef specials and a table reservation form"},
    {"title": "🛍️ Online Store", "prompt": "Build an online store for handmade products with product grid, categories and a working cart"},
    {"title": "💼 Portfolio", "prompt": "Design a developer portfolio with projects showcase, skills and a contact form"},
    {"title": "✅ Todo App", "prompt": "Create a todo list app with categories, filters and progress tracking"},
    {"title": "🚀 SaaS Landing Page", "prompt": "Build a SaaS landing page with features, pricing tiers with monthly/yearly toggle and FAQ"},
    {"title": "📊 Admin Dashboard", "prompt": "Create an analytics dashboard with stat cards, a chart and a customers table"},
]


def _project_folder(project_id):
    folder = (WORKSPACE_DIR / project_id).resolve()
    workspace = WORKSPACE_DIR.resolve()
    if workspace not in folder.parents and folder != workspace:
        raise ValueError("Invalid project ID.")
    return folder


def _get_or_404(project_id):
    project = project_store.get_project(project_id)
    if project is None:
        return None, (jsonify({"success": False, "message": "Project not found"}), 404)
    return project, None


def _derived_name(data):
    name = (data.get("name") or "").strip()
    if name and name.lower() not in ("untitled project", "untitled"):
        return name[:60]
    prompt = (data.get("prompt") or "").strip()
    if prompt:
        words = [w for w in prompt.split() if w.lower() not in
                 {"build", "create", "make", "website", "with", "that", "page", "for", "the", "and", "a", "an"}]
        if words:
            return " ".join(words[:4]).title()[:60]
    return "Untitled Project"


@project_bp.get("/templates")
def list_templates():
    return jsonify({"success": True, "templates": TEMPLATES})


@project_bp.post("/projects")
def create_project():
    data = request.get_json(silent=True) or {}
    project_id = uuid.uuid4().hex[:12]
    name = _derived_name(data)
    prompt = (data.get("prompt") or "").strip()

    project_store.create_project(project_id, name, prompt)

    # Starter files so the project is previewable immediately;
    # the agent pipeline overwrites them with prompt-specific code.
    plan = {"project_name": name, "style": {}, "features": []}
    starter = template_engine.generate_files(plan, prompt)
    starter.pop("__domain__", None)
    for path, content in starter.items():
        try:
            FileService.write_file(project_id, path, content)
        except ValueError:
            continue

    project = project_store.get_project(project_id)
    return jsonify({"success": True, "project_id": project_id, "project": project}), 201


@project_bp.get("/projects")
def list_projects():
    return jsonify({"success": True, "projects": project_store.list_projects()})


@project_bp.get("/projects/<project_id>")
def get_project(project_id):
    try:
        project, error = _get_or_404(project_id)
    except ValueError:
        return jsonify({"success": False, "message": "Invalid project ID."}), 400
    if error:
        return error
    project["messages"] = project_store.get_messages(project_id)
    try:
        project["files"] = FileService.list_files(project_id)
    except ValueError:
        project["files"] = []
    return jsonify({"success": True, "project": project})


@project_bp.patch("/projects/<project_id>")
def rename_project(project_id):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"success": False, "message": "name is required"}), 400
    _, error = _get_or_404(project_id)
    if error:
        return error
    project = project_store.update_project(project_id, name=name[:80])
    return jsonify({"success": True, "project": project})


@project_bp.delete("/projects/<project_id>")
def delete_project(project_id):
    _, error = _get_or_404(project_id)
    if error:
        return error
    try:
        folder = _project_folder(project_id)
        if folder.exists():
            shutil.rmtree(folder)
    except ValueError:
        return jsonify({"success": False, "message": "Invalid project ID."}), 400
    project_store.delete_project(project_id)
    return jsonify({"success": True, "message": "Project deleted"})


@project_bp.post("/projects/<project_id>/publish")
def publish_project(project_id):
    project, error = _get_or_404(project_id)
    if error:
        return error
    updated = project_store.update_project(project_id, published=True)
    return jsonify({
        "success": True,
        "project": updated,
        "published_url": f"/api/preview/{project_id}/page",
        "mode": updated["preview_mode"],
        "message": "Project published. Share the preview URL or download the ZIP.",
    })


@project_bp.post("/projects/<project_id>/build")
def build_project(project_id):
    _, error = _get_or_404(project_id)
    if error:
        return error
    result = ExecutionService().run_build(project_id)
    if result.get("preview_mode"):
        project_store.update_project(project_id, preview_mode=result["preview_mode"])
    return jsonify({"success": bool(result.get("success")), "result": result,
                    "preview_mode": result.get("preview_mode", "html")})


@project_bp.get("/projects/<project_id>/export")
def export_project(project_id):
    _, error = _get_or_404(project_id)
    if error:
        return error
    folder = _project_folder(project_id)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for relative in FileService.list_files(project_id):
            source = folder / relative
            if source.is_file():
                archive.write(source, arcname=relative)
    buffer.seek(0)
    return send_file(buffer, mimetype="application/zip", as_attachment=True,
                     download_name=f"szam-{project_id}.zip")


@project_bp.get("/projects/<project_id>/files")
def get_files(project_id):
    _, error = _get_or_404(project_id)
    if error:
        return error
    try:
        files = FileService.list_files(project_id)
    except ValueError:
        return jsonify({"success": False, "message": "Invalid project ID."}), 400
    return jsonify({"success": True, "files": files})


@project_bp.get("/projects/<project_id>/files/content")
def get_file_content(project_id):
    file_path = request.args.get("path")
    if not file_path:
        return jsonify({"success": False, "message": "File path is required"}), 400

    _, error = _get_or_404(project_id)
    if error:
        return error

    try:
        content = FileService.read_file(project_id, file_path)
    except FileNotFoundError:
        return jsonify({"success": False, "message": "File not found"}), 404
    except (ValueError, UnicodeDecodeError) as e:
        return jsonify({"success": False, "message": str(e)}), 400

    return jsonify({"success": True, "path": file_path, "content": content})


@project_bp.put("/projects/<project_id>/files")
def save_file(project_id):
    data = request.get_json(silent=True) or {}
    file_path = data.get("path")
    content = data.get("content", "")

    if not file_path:
        return jsonify({"success": False, "message": "File path is required"}), 400

    _, error = _get_or_404(project_id)
    if error:
        return error

    try:
        FileService.write_file(project_id, file_path, content)
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400

    project_store.touch_project(project_id)
    return jsonify({"success": True, "message": "File saved", "path": file_path})
