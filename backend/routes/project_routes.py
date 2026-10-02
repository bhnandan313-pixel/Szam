from flask import Blueprint, request, jsonify
from pathlib import Path
import uuid

from config import WORKSPACE_DIR

project_bp = Blueprint("projects", __name__)


def project_path(project_id):
    return WORKSPACE_DIR / project_id


@project_bp.post("/projects")
def create_project():
    data = request.get_json(silent=True) or {}

    name = data.get("name", "Untitled Project")
    project_id = str(uuid.uuid4())[:8]

    folder = project_path(project_id)
    folder.mkdir(parents=True, exist_ok=True)

    # Basic starter files
    (folder / "src").mkdir(exist_ok=True)

    (folder / "src" / "App.jsx").write_text(
        """function App() {
  return (
    <div>
      <h1>Hello from AI Website Builder</h1>
    </div>
  );
}

export default App;
""",
        encoding="utf-8"
    )

    (folder / "package.json").write_text(
        """{
  "name": "generated-project",
  "private": true,
  "version": "0.0.1"
}
""",
        encoding="utf-8"
    )

    return jsonify({
        "success": True,
        "project_id": project_id,
        "name": name
    }), 201


@project_bp.get("/projects/<project_id>")
def get_project(project_id):
    folder = project_path(project_id)

    if not folder.exists():
        return jsonify({
            "success": False,
            "message": "Project not found"
        }), 404

    return jsonify({
        "success": True,
        "project_id": project_id
    })


@project_bp.get("/projects/<project_id>/files")
def get_files(project_id):
    folder = project_path(project_id)

    if not folder.exists():
        return jsonify({
            "success": False,
            "message": "Project not found"
        }), 404

    files = []

    for path in folder.rglob("*"):
        if path.is_file():
            relative_path = path.relative_to(folder)
            files.append(str(relative_path).replace("\\", "/"))

    return jsonify({
        "success": True,
        "files": files
    })


@project_bp.get("/projects/<project_id>/files/content")
def get_file_content(project_id):
    file_path = request.args.get("path")

    if not file_path:
        return jsonify({
            "success": False,
            "message": "File path is required"
        }), 400

    folder = project_path(project_id)

    if not folder.exists():
        return jsonify({
            "success": False,
            "message": "Project not found"
        }), 404

    target = (folder / file_path).resolve()

    # Prevent ../ path traversal
    if folder.resolve() not in target.parents:
        return jsonify({
            "success": False,
            "message": "Invalid file path"
        }), 400

    if not target.exists() or not target.is_file():
        return jsonify({
            "success": False,
            "message": "File not found"
        }), 404

    content = target.read_text(encoding="utf-8")

    return jsonify({
        "success": True,
        "path": file_path,
        "content": content
    })


@project_bp.put("/projects/<project_id>/files")
def save_file(project_id):
    data = request.get_json(silent=True) or {}

    file_path = data.get("path")
    content = data.get("content", "")

    if not file_path:
        return jsonify({
            "success": False,
            "message": "File path is required"
        }), 400

    folder = project_path(project_id)

    if not folder.exists():
        return jsonify({
            "success": False,
            "message": "Project not found"
        }), 404

    target = (folder / file_path).resolve()

    # Prevent path traversal
    if folder.resolve() not in target.parents:
        return jsonify({
            "success": False,
            "message": "Invalid file path"
        }), 400

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

    return jsonify({
        "success": True,
        "message": "File saved",
        "path": file_path
    })