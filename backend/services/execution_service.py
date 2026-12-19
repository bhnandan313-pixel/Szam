# backend/services/execution_service.py
"""Builds/tests generated projects.

Priority order:
1. Docker sandbox build (only when SANDBOX_ENABLED=true and Docker runs).
2. Real local build: `npm install` (if needed) + `npm run build` — this is
   what makes the preview a *real* built React app instead of a fake
   static page.
3. Lightweight local validation (file/structure checks) when Node/npm is
   unavailable; the preview then falls back to the single-file
   preview.html and the result says so honestly.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from config import WORKSPACE_DIR, BUILD_TIMEOUT, NODE_AVAILABLE_HINT
from sandbox.docker_manager import DockerManager


class ExecutionService:

    def __init__(self):
        self.docker = DockerManager()

    # ------------------------------------------------------------------ API
    def run_build(self, project_id: str) -> dict:
        project_path = (WORKSPACE_DIR / project_id).resolve()
        workspace = WORKSPACE_DIR.resolve()

        if workspace not in project_path.parents and project_path != workspace:
            return {"success": False, "status": "failed",
                    "message": "Invalid project ID.", "preview_mode": "html"}

        if not project_path.exists():
            return {"success": False, "status": "failed",
                    "message": "Project does not exist.", "preview_mode": "html"}

        sandbox_enabled = os.getenv("SANDBOX_ENABLED", "false").lower() == "true"
        if sandbox_enabled and self.docker.docker_available():
            result = self.docker.build_project(project_path)
            result["preview_mode"] = "build" if result.get("success") else "html"
            return result

        if NODE_AVAILABLE_HINT and shutil.which("npm"):
            return self._npm_build(project_path)

        result = self._local_validation_test(project_path)
        if result.get("success"):
            result["status"] = "passed_with_fallback"
            result["message"] = (
                "npm not found — structure validated; serving the "
                "lightweight preview.html instead of a built app."
            )
        result["preview_mode"] = "html"
        return result

    # ------------------------------------------------------------- npm build
    def _run(self, args, cwd: Path, timeout: int):
        if os.name == "nt":
            command = " ".join(args)
            return subprocess.run(command, cwd=str(cwd), shell=True,
                                  capture_output=True, text=True, timeout=timeout)
        return subprocess.run(args, cwd=str(cwd),
                              capture_output=True, text=True, timeout=timeout)

    def _npm_build(self, project_path: Path) -> dict:
        output_parts = []
        try:
            if not (project_path / "node_modules").exists():
                output_parts.append("Installing dependencies (npm install)…")
                install = self._run(
                    ["npm", "install", "--no-audit", "--no-fund"],
                    project_path, timeout=BUILD_TIMEOUT,
                )
                output_parts.append((install.stdout + install.stderr)[-3000:])
                if install.returncode != 0:
                    return {
                        "success": False, "status": "failed", "preview_mode": "html",
                        "message": "npm install failed.",
                        "output": "\n".join(output_parts)[-8000:],
                    }

            build = self._run(["npm", "run", "build"], project_path, timeout=BUILD_TIMEOUT)
            output_parts.append((build.stdout + build.stderr)[-5000:])

            if build.returncode == 0 and (project_path / "dist" / "index.html").exists():
                return {
                    "success": True, "status": "passed", "preview_mode": "build",
                    "message": "Project built successfully (real npm build).",
                    "output": "\n".join(output_parts)[-8000:],
                }

            return {
                "success": False, "status": "failed", "preview_mode": "html",
                "message": "npm run build failed.",
                "output": "\n".join(output_parts)[-8000:],
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False, "status": "timeout", "preview_mode": "html",
                "message": f"Build timed out after {BUILD_TIMEOUT}s.",
                "output": "\n".join(output_parts)[-8000:],
            }
        except Exception as error:  # never crash the pipeline on build infra issues
            return {
                "success": False, "status": "error", "preview_mode": "html",
                "message": f"Build error: {error}",
                "output": "\n".join(output_parts)[-8000:],
            }

    # ---------------------------------------------------- lightweight checks
    def _local_validation_test(self, project_path: Path) -> dict:
        errors = []

        pkg_file = project_path / "package.json"
        if not pkg_file.exists():
            errors.append("package.json is missing.")
        else:
            try:
                pkg_data = json.loads(pkg_file.read_text(encoding="utf-8"))
                if not isinstance(pkg_data, dict):
                    errors.append("package.json does not contain a JSON object.")
            except Exception as e:
                errors.append(f"package.json has invalid JSON syntax: {e}")

        if not (project_path / "vite.config.js").exists():
            errors.append("vite.config.js is missing.")

        index_file = project_path / "index.html"
        if not index_file.exists():
            errors.append("index.html is missing.")
        else:
            content = index_file.read_text(encoding="utf-8")
            if 'id="root"' not in content and "id='root'" not in content:
                errors.append("index.html is missing a #root element container.")

        app_file = project_path / "src" / "App.jsx"
        if not app_file.exists():
            errors.append("src/App.jsx is missing.")
        else:
            app_code = app_file.read_text(encoding="utf-8")
            if not self._check_balanced_brackets(app_code):
                errors.append("src/App.jsx has unbalanced brackets, braces, or parentheses.")
            if "export default" not in app_code and "export {" not in app_code:
                errors.append("src/App.jsx is missing an export statement.")

        main_file = project_path / "src" / "main.jsx"
        if not main_file.exists():
            errors.append("src/main.jsx is missing.")
        else:
            main_code = main_file.read_text(encoding="utf-8")
            if not self._check_balanced_brackets(main_code):
                errors.append("src/main.jsx has unbalanced brackets or parentheses.")

        preview_file = project_path / "preview.html"
        if preview_file.exists():
            prev_content = preview_file.read_text(encoding="utf-8")
            if "<html" not in prev_content.lower() or "<body" not in prev_content.lower():
                errors.append("preview.html is not a complete HTML document.")

        if errors:
            return {
                "success": False, "status": "failed", "preview_mode": "html",
                "message": f"Validation failed ({len(errors)} issues found).",
                "output": "\n".join(f"- {err}" for err in errors),
            }

        return {
            "success": True, "status": "passed", "preview_mode": "html",
            "message": "Project validation passed successfully.",
            "output": "All files verified: package.json, vite.config.js, index.html, preview.html, src/main.jsx, src/App.jsx.",
        }

    @staticmethod
    def _check_balanced_brackets(code: str) -> bool:
        cleaned = re.sub(r'(".*?"|\'.*?\'|`.*?`)', '', code, flags=re.DOTALL)
        cleaned = re.sub(r'//.*', '', cleaned)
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
