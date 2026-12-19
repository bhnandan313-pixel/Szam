from services.file_service import FileService
from services.execution_service import ExecutionService


class TesterAgent:

    def __init__(self):
        self.executor = ExecutionService()

    def test(self, project_id: str) -> dict:

        files = FileService.list_files(
            project_id
        )

        if not files:
            return {
                "success": False,
                "status": "failed",
                "message": "Project contains no files."
            }

        required_files = [
            "package.json",
            "vite.config.js",
            "index.html",
            "src/main.jsx",
            "src/App.jsx",
            "src/index.css",
            "preview.html",
        ]

        missing = [
            file
            for file in required_files
            if file not in files
        ]

        if missing:
            return {
                "success": False,
                "status": "failed",
                "message": "Required files are missing: " + ", ".join(missing),
                "missing_files": missing,
                "preview_mode": "html",
            }

        result = self.executor.run_build(
            project_id
        )

        return result