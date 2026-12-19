import json
import re

from services.llm_service import llm_chat, LLMError
from services.file_service import FileService
from agents import templates as template_engine

ALLOWED_EXTENSIONS = {".jsx", ".js", ".css", ".html", ".json", ".md"}
BLOCKED_NAMES = {".env", ".env.local", ".env.production"}
REQUIRED_FILES = [
    "package.json",
    "vite.config.js",
    "index.html",
    "src/main.jsx",
    "src/App.jsx",
    "src/index.css",
    "preview.html",
]
MAX_FILE_SIZE = 200_000
MAX_FILES = 40


class CoderAgent:
    SYSTEM_PROMPT = """
You are the Coder Agent of an AI website builder (like Lovable).

Generate a small, complete, runnable React + Vite website from the plan.

Return ONLY valid JSON in this exact structure:
{
  "files": {
    "package.json": "...",
    "vite.config.js": "...",
    "index.html": "...",
    "src/main.jsx": "...",
    "src/App.jsx": "...",
    "src/index.css": "...",
    "preview.html": "..."
  }
}

Rules:
- React (functional components + hooks) for src/ files. Only import from 'react'.
- Everything must be self-contained: no backend, no APIs, no external assets
  besides Google Fonts. Use emoji/CSS for visuals instead of images.
- Make the app genuinely interactive (useState for forms, carts, filters,
  toggles, tabs — whatever fits the plan).
- preview.html: a FULLY self-contained single HTML file (inline <style> and
  vanilla <script>) reproducing the app's look and main interactions.
  No module scripts, no external files, no JSX.
- Do not create .env files. No markdown outside the JSON.
"""

    def generate(self, project_id: str, plan: dict, prompt: str = "", feedback: str = "", llm_overrides: dict = None) -> dict:
        user_prompt = f"""
PROJECT PLAN:

{json.dumps(plan, indent=2)}

ORIGINAL USER REQUEST:
{prompt}

REVIEW FEEDBACK:
{feedback or "No previous feedback. Generate the initial project."}
"""

        template_files = template_engine.generate_files(plan, prompt)
        domain = template_files.pop("__domain__", "landing")

        source = "template"
        files = None
        try:
            response = llm_chat(self.SYSTEM_PROMPT, user_prompt, **(llm_overrides or {}))
            files = self._parse_files(response)
            if files:
                source = "llm"
        except (LLMError, json.JSONDecodeError, ValueError, KeyError, TypeError):
            files = None

        if not files:
            files = template_files
        else:
            # Fill anything the LLM omitted/invalid from the template set,
            # and always use the standard vite config (base './' so the
            # built app can be served from the preview sub-path).
            for path in REQUIRED_FILES:
                if path not in files:
                    files[path] = template_files[path]
            files["vite.config.js"] = template_files["vite.config.js"]
            source = "llm" if all(k in files for k in REQUIRED_FILES) else "llm+template"

        written_files = []
        for path, content in files.items():
            if path not in REQUIRED_FILES and not self._is_safe_generated_path(path):
                continue
            try:
                FileService.write_file(project_id, path, content)
                written_files.append(path)
            except ValueError:
                continue

        return {
            "success": bool(written_files),
            "files": sorted(written_files),
            "source": source,
            "domain": domain,
        }

    @staticmethod
    def _is_safe_generated_path(path: str) -> bool:
        if not path or path.startswith(("/", "\\")) or ".." in path.split("/"):
            return False
        name = path.rsplit("/", 1)[-1].lower()
        if name in BLOCKED_NAMES:
            return False
        dot = name.rfind(".")
        ext = name[dot:] if dot >= 0 else ""
        return ext in ALLOWED_EXTENSIONS

    @staticmethod
    def _parse_files(text: str) -> dict:
        text = (text or "").strip()
        text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"```$", "", text).strip()

        # Tolerate prose around the JSON object.
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("Coder response contains no JSON object.")
        data = json.loads(text[start:end + 1])

        files = data.get("files")
        if not isinstance(files, dict) or not files:
            raise ValueError("Coder response does not contain files.")

        cleaned = {}
        for path, content in list(files.items())[:MAX_FILES]:
            if not isinstance(content, str):
                continue
            if len(content) > MAX_FILE_SIZE:
                continue
            if path in REQUIRED_FILES or CoderAgent._is_safe_generated_path(str(path)):
                cleaned[str(path)] = content
        if not cleaned:
            raise ValueError("Coder response contained no usable files.")
        return cleaned
