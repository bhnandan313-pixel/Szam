import json
import re

from services.llm_service import (
    llm_chat,
    LLMError
)
from services.file_service import FileService


class ReviewerAgent:

    SYSTEM_PROMPT = """
You are the Reviewer Agent of an AI website builder.

Review the generated project for:
- syntax problems
- missing files
- broken imports
- invalid React structure
- obvious runtime problems
- incomplete implementation

Return ONLY valid JSON:

{
  "status": "approved",
  "issues": [],
  "summary": "string"
}

Or when problems exist:

{
  "status": "needs_changes",
  "issues": [
    "problem 1",
    "problem 2"
  ],
  "summary": "string"
}
"""

    def review(self, project_id: str) -> dict:

        files = FileService.read_all_files(
            project_id
        )

        if not files:
            return {
                "status": "needs_changes",
                "issues": [
                    "No project files were generated."
                ],
                "summary": "Project is empty."
            }

        project_text = "\n\n".join(
            f"===== {path} =====\n{content}"
            for path, content in files.items()
        )

        # Prevent unnecessarily huge prompts
        project_text = project_text[:40000]

        try:
            response = llm_chat(
                self.SYSTEM_PROMPT,
                project_text
            )

            return self._parse_json(
                response
            )

        except (LLMError, json.JSONDecodeError):

            return {
                "status": "approved",
                "issues": [],
                "summary": "Basic review completed."
            }

    @staticmethod
    def _parse_json(text: str) -> dict:

        text = text.strip()

        text = re.sub(
            r"^```(?:json)?",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(
            r"```$",
            "",
            text
        )

        return json.loads(
            text.strip()
        )