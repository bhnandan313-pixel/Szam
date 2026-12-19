# backend/services/preview_service.py

import re
from pathlib import Path
from config import WORKSPACE_DIR


class PreviewService:
    """
    Handles retrieval and on-the-fly synthesis of project preview HTML.
    """

    @staticmethod
    def get_project_path(project_id: str) -> Path:
        project_path = (WORKSPACE_DIR / project_id).resolve()
        workspace = WORKSPACE_DIR.resolve()

        if workspace not in project_path.parents and project_path != workspace:
            raise ValueError("Invalid project ID: path traversal detected.")

        if not project_path.exists():
            raise FileNotFoundError(f"Project '{project_id}' does not exist.")

        return project_path

    @classmethod
    def get_dist_dir(cls, project_id: str):
        """Return the built dist dir if a real build exists, else None."""
        project_path = cls.get_project_path(project_id)
        dist = project_path / "dist"
        if (dist / "index.html").exists():
            return dist
        return None

    @classmethod
    def get_preview_info(cls, project_id: str) -> dict:
        """Describe what the preview should serve for this project."""
        try:
            project_path = cls.get_project_path(project_id)
        except (ValueError, FileNotFoundError) as e:
            return {"success": False, "message": str(e)}

        dist_entry = project_path / "dist" / "index.html"
        if dist_entry.exists():
            return {
                "success": True,
                "project_id": project_id,
                "mode": "build",
                "entry": "dist/index.html",
                "html": dist_entry.read_text(encoding="utf-8"),
            }

        result = cls.get_preview(project_id)
        result["mode"] = "html"
        return result

    @classmethod
    def get_preview(cls, project_id: str) -> dict:
        try:
            project_path = cls.get_project_path(project_id)
        except (ValueError, FileNotFoundError) as e:
            return {
                "success": False,
                "message": str(e)
            }

        preview_file = project_path / "preview.html"

        if preview_file.exists():
            content = preview_file.read_text(encoding="utf-8")
            return {
                "success": True,
                "project_id": project_id,
                "html": content
            }

        # If preview.html was not generated yet, synthesize one from existing files
        synthesized = cls.synthesize_preview(project_path)
        if synthesized:
            return {
                "success": True,
                "project_id": project_id,
                "html": synthesized,
                "synthesized": True
            }

        return {
            "success": False,
            "project_id": project_id,
            "message": "No preview available yet for this project."
        }

    @classmethod
    def synthesize_preview(cls, project_path: Path) -> str:
        """
        Synthesizes a standalone preview HTML from index.html / src/App.jsx / src/index.css
        if preview.html is missing.
        """
        app_file = project_path / "src" / "App.jsx"
        css_file = project_path / "src" / "index.css"
        index_file = project_path / "index.html"

        css_content = ""
        if css_file.exists():
            css_content = css_file.read_text(encoding="utf-8")

        # If an index.html exists, check if it's already a complete standalone HTML
        if index_file.exists():
            index_content = index_file.read_text(encoding="utf-8")
            if "<body" in index_content and "<script" not in index_content:
                return index_content

        # Extract basic JSX elements from App.jsx if present
        body_html = ""
        if app_file.exists():
            app_code = app_file.read_text(encoding="utf-8")
            # Extract JSX return statement
            match = re.search(r"return\s*\(\s*(<[\s\S]*?>)\s*\);", app_code)
            if match:
                raw_jsx = match.group(1)
                # Convert className to class
                body_html = re.sub(r'className="([^"]*)"', r'class="\1"', raw_jsx)
                # Remove self-closing tags on non-void elements
                body_html = re.sub(r'<([A-Z]\w+)[^>]*>(.*?)</\1>', r'<div>\2</div>', body_html)
            else:
                body_html = "<div style='padding: 40px; text-align: center;'><h1>Preview</h1><p>Website loaded.</p></div>"
        else:
            return ""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Preview</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: 'Inter', Arial, sans-serif;
      background: #0f172a;
      color: #f8fafc;
      min-height: 100vh;
    }}
    {css_content}
  </style>
</head>
<body>
  {body_html}
</body>
</html>"""
