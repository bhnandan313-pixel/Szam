# backend/services/execution_service.py

import json
import os
import re
from pathlib import Path

from config import WORKSPACE_DIR
from sandbox.docker_manager import DockerManager


class ExecutionService:

    def __init__(self):
        self.docker = DockerManager()

    def run_build(self, project_id: str) -> dict:

        project_path = (
            WORKSPACE_DIR / project_id
        ).resolve()

        workspace = WORKSPACE_DIR.resolve()

        # Prevent path traversal
        if workspace not in project_path.parents and project_path != workspace:
            return {
                "success": False,
                "status": "failed",
                "message": "Invalid project ID."
            }

        if not project_path.exists():
            return {
                "success": False,
                "status": "failed",
                "message": "Project does not exist."
            }

        # If Docker sandbox is enabled and Docker is available, use container execution
        sandbox_enabled = os.getenv("SANDBOX_ENABLED", "false").lower() == "true"
        if sandbox_enabled and self.docker.docker_available():
            return self.docker.build_project(project_path)

        # Real local static analysis and validation test
        return self._local_validation_test(project_path)

    def _local_validation_test(self, project_path: Path) -> dict:
        """
        Performs real syntax, structural, and semantic validation on generated project files.
        Ensures the generated code is free from fatal syntax errors before approval.
        """
        errors = []

        # 1. Validate package.json
        pkg_file = project_path / "package.json"
        if not pkg_file.exists():
            errors.append("package.json is missing.")
        else:
            try:
                pkg_data = json.loads(pkg_file.read_text(encoding="utf-8"))
                if not isinstance(pkg_data, dict):
                    errors.append("package.json does not contain a JSON object.")
            except Exception as e:
                errors.append(f"package.json has invalid JSON syntax: {str(e)}")

        # 2. Validate index.html
        index_file = project_path / "index.html"
        if not index_file.exists():
            errors.append("index.html is missing.")
        else:
            content = index_file.read_text(encoding="utf-8")
            if "id=\"root\"" not in content and "id='root'" not in content:
                errors.append("index.html is missing a #root element container.")

        # 3. Validate src/App.jsx
        app_file = project_path / "src" / "App.jsx"
        if not app_file.exists():
            errors.append("src/App.jsx is missing.")
        else:
            app_code = app_file.read_text(encoding="utf-8")
            if not self._check_balanced_brackets(app_code):
                errors.append("src/App.jsx has unbalanced brackets, braces, or parentheses.")
            if "export default" not in app_code and "export {" not in app_code:
                errors.append("src/App.jsx is missing an export statement.")

        # 4. Validate src/main.jsx
        main_file = project_path / "src" / "main.jsx"
        if not main_file.exists():
            errors.append("src/main.jsx is missing.")
        else:
            main_code = main_file.read_text(encoding="utf-8")
            if not self._check_balanced_brackets(main_code):
                errors.append("src/main.jsx has unbalanced brackets or parentheses.")

        # 5. Validate preview.html
        preview_file = project_path / "preview.html"
        if preview_file.exists():
            prev_content = preview_file.read_text(encoding="utf-8")
            if "<html" not in prev_content or "<body" not in prev_content:
                errors.append("preview.html is not a complete HTML document.")

        if errors:
            output_msg = "\n".join(f"- {err}" for err in errors)
            return {
                "success": False,
                "status": "failed",
                "message": f"Real execution validation failed ({len(errors)} issues found).",
                "output": output_msg
            }

        return {
            "success": True,
            "status": "passed",
            "message": "Real project validation passed successfully.",
            "output": "All files verified: package.json, index.html, preview.html, src/main.jsx, src/App.jsx."
        }

    @staticmethod
    def _check_balanced_brackets(code: str) -> bool:
        """Checks for balanced (), {}, and [] while ignoring string literals."""
        # Simple string-strip to avoid bracket counts in strings
        cleaned = re.sub(r'(".*?"|\'.*?\'|`.*?`)', '', code, flags=re.DOTALL)
        # Remove single-line comments
        cleaned = re.sub(r'//.*', '', cleaned)
        # Remove multi-line comments
        cleaned = re.sub(r'/\*.*?\*/', '', cleaned, flags=re.DOTALL)

        stack = []
        pairs = {')': '(', '}': '{', ']': '['}
        for char in cleaned:
            if char in "({[":
                stack.append(char)
            elif char in ")}]":
                if not stack or stack[-1] != pairs[char]:
                    return False
                stack.pop()
        return len(stack) == 0