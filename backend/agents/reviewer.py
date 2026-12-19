import json
import re

from services.llm_service import llm_chat, LLMError
from services.file_service import FileService
from services.execution_service import ExecutionService


class ReviewerAgent:
    """Reviews generated code.

    Deterministic local checks always run first and block approval on real
    problems (missing files, broken structure). The LLM review is an
    additional pass when a provider is configured — it can only add issues,
    never override a local failure, and its absence never auto-approves
    broken code (the old behaviour).
    """

    SYSTEM_PROMPT = """
You are the Reviewer Agent of an AI website builder.
Review the generated project for: syntax problems, missing files, broken
imports, invalid React structure, obvious runtime problems, incomplete
implementation.
Return ONLY valid JSON:
{"status": "approved", "issues": [], "summary": "string"}
or {"status": "needs_changes", "issues": ["problem"], "summary": "string"}
"""

    REQUIRED = ["package.json", "vite.config.js", "index.html",
                "src/main.jsx", "src/App.jsx", "src/index.css", "preview.html"]

    def review(self, project_id: str, llm_overrides: dict = None) -> dict:
        files = FileService.list_files(project_id)
        issues = []

        if not files:
            return {
                "status": "needs_changes",
                "issues": ["No project files were generated."],
                "summary": "Project is empty.",
            }

        for required in self.REQUIRED:
            if required not in files:
                issues.append(f"Missing required file: {required}")

        contents = {}
        for path in self.REQUIRED:
            if path in files:
                try:
                    contents[path] = FileService.read_file(project_id, path)
                except (FileNotFoundError, ValueError, UnicodeDecodeError) as e:
                    issues.append(f"Could not read {path}: {e}")

        if "package.json" in contents:
            try:
                pkg = json.loads(contents["package.json"])
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                if "react" not in deps:
                    issues.append("package.json is missing the react dependency.")
                if "vite" not in deps:
                    issues.append("package.json is missing the vite dev dependency.")
                if pkg.get("scripts", {}).get("build") != "vite build":
                    issues.append('package.json build script must be "vite build".')
            except json.JSONDecodeError as e:
                issues.append(f"package.json is invalid JSON: {e}")

        if "index.html" in contents:
            html = contents["index.html"]
            if 'id="root"' not in html and "id='root'" not in html:
                issues.append('index.html is missing the #root element.')
            if "/src/main.jsx" not in html:
                issues.append("index.html does not load /src/main.jsx.")

        for jsx in ("src/App.jsx", "src/main.jsx"):
            if jsx in contents:
                if not ExecutionService._check_balanced_brackets(contents[jsx]):
                    issues.append(f"{jsx} has unbalanced brackets/braces/parentheses.")
        if "src/App.jsx" in contents and "export default" not in contents["src/App.jsx"] \
                and "export {" not in contents["src/App.jsx"]:
            issues.append("src/App.jsx is missing an export statement.")

        if "preview.html" in contents:
            prev = contents["preview.html"]
            if "<html" not in prev.lower() or "<body" not in prev.lower():
                issues.append("preview.html is not a complete HTML document.")

        if issues:
            return {
                "status": "needs_changes",
                "issues": issues,
                "summary": f"Local review found {len(issues)} issue(s).",
            }

        # Local checks passed — optional LLM quality pass.
        llm_issues = self._llm_review(project_id, contents, llm_overrides)
        if llm_issues:
            return {
                "status": "needs_changes",
                "issues": llm_issues,
                "summary": "LLM review requested revisions.",
            }

        return {
            "status": "approved",
            "issues": [],
            "summary": f"Local checks passed ({len(files)} files reviewed)"
                       + (" with LLM review." if llm_issues is not None else "."),
        }

    def _llm_review(self, project_id: str, contents: dict, llm_overrides: dict = None):
        """Return a list of LLM-found issues, or None if LLM unavailable/ok."""
        project_text = "\n\n".join(
            f"===== {path} =====\n{content}" for path, content in contents.items()
        )[:40000]
        try:
            response = llm_chat(self.SYSTEM_PROMPT, project_text, **(llm_overrides or {}))
            data = self._parse_json(response)
        except (LLMError, json.JSONDecodeError, ValueError, KeyError, TypeError):
            return None
        if data.get("status") == "needs_changes":
            issues = [str(i) for i in data.get("issues", []) if str(i).strip()]
            return issues or ["LLM reviewer requested revisions (no details given)."]
        return None

    @staticmethod
    def _parse_json(text: str) -> dict:
        text = (text or "").strip()
        text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"```$", "", text).strip()
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("No JSON object in reviewer response.")
        return json.loads(text[start:end + 1])
