import mimetypes
from pathlib import Path

from flask import Blueprint, jsonify, Response, request, send_file

from services.preview_service import PreviewService

preview_bp = Blueprint("preview", __name__)


@preview_bp.get("/preview/<project_id>")
def get_preview(project_id):
    """JSON preview info (backwards compatible) + mode/page URL."""
    info = PreviewService.get_preview_info(project_id)
    if not info.get("success"):
        return jsonify(info), 404
    info["url"] = f"/api/preview/{project_id}/page"
    return jsonify(info)


@preview_bp.get("/preview/<project_id>/page")
def get_preview_page(project_id):
    """Serve the preview entry document.

    Built apps (dist/index.html, assets referenced relatively thanks to
    vite `base: './'`) win over the lightweight preview.html fallback.
    """
    try:
        dist = PreviewService.get_dist_dir(project_id)
    except (ValueError, FileNotFoundError) as e:
        return Response(f"<!DOCTYPE html><html><body><h1>{e}</h1></body></html>",
                        status=404, mimetype="text/html")
    if dist is not None:
        return send_file(dist / "index.html", mimetype="text/html; charset=utf-8")

    result = PreviewService.get_preview(project_id)
    if not result.get("success") or "html" not in result:
        return Response(
            "<!DOCTYPE html><html><body><h1>Preview Not Available</h1>"
            "<p>Generate the app first, then the preview will appear here.</p></body></html>",
            status=404, mimetype="text/html",
        )
    return Response(result["html"], mimetype="text/html; charset=utf-8")


@preview_bp.get("/preview/<project_id>/file/<path:asset_path>")
def get_preview_asset(project_id, asset_path):
    """Serve a built asset (JS/CSS/images) from dist/ with traversal guard."""
    try:
        dist = PreviewService.get_dist_dir(project_id)
    except (ValueError, FileNotFoundError):
        dist = None
    if dist is None:
        return jsonify({"success": False, "message": "No built preview available."}), 404

    target = (dist / asset_path).resolve()
    if dist.resolve() not in target.parents and target != dist.resolve():
        return jsonify({"success": False, "message": "Invalid asset path."}), 400
    if not target.exists() or not target.is_file():
        return jsonify({"success": False, "message": "Asset not found."}), 404

    mimetype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
    if request.args.get("download"):
        return send_file(target, mimetype=mimetype, as_attachment=True,
                         download_name=Path(asset_path).name)
    return send_file(target, mimetype=mimetype)


@preview_bp.get("/preview/<project_id>/<path:asset_path>")
def get_preview_dist_asset(project_id, asset_path):
    """Serve relative assets of the built app (e.g. ./assets/index-*.js
    referenced from dist/index.html resolve to /preview/<id>/assets/...)."""
    if asset_path in ("page", "raw") or asset_path.startswith("file/"):
        return jsonify({"success": False, "message": "Not found."}), 404
    try:
        dist = PreviewService.get_dist_dir(project_id)
    except (ValueError, FileNotFoundError):
        dist = None
    if dist is None:
        return jsonify({"success": False, "message": "No built preview available."}), 404
    target = (dist / asset_path).resolve()
    if dist.resolve() not in target.parents:
        return jsonify({"success": False, "message": "Invalid asset path."}), 400
    if not target.exists() or not target.is_file():
        return jsonify({"success": False, "message": "Asset not found."}), 404
    mimetype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
    return send_file(target, mimetype=mimetype)


@preview_bp.get("/preview/<project_id>/raw")
def get_preview_raw(project_id):
    """Backwards-compatible alias for the preview page."""
    return get_preview_page(project_id)
