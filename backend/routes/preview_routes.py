from flask import Blueprint, jsonify, Response

from services.preview_service import PreviewService

preview_bp = Blueprint("preview", __name__)


@preview_bp.get("/preview/<project_id>")
def get_preview(project_id):
    result = PreviewService.get_preview(project_id)

    if not result.get("success"):
        return jsonify(result), 404

    return jsonify(result)


@preview_bp.get("/preview/<project_id>/raw")
def get_preview_raw(project_id):
    result = PreviewService.get_preview(project_id)

    if not result.get("success") or "html" not in result:
        return Response(
            "<!DOCTYPE html><html><body><h1>Preview Not Available</h1></body></html>",
            status=404,
            mimetype="text/html"
        )

    return Response(
        result["html"],
        mimetype="text/html; charset=utf-8"
    )