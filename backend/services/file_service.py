from pathlib import Path

from config import WORKSPACE_DIR


BLOCKED_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "id_rsa",
    "id_ed25519"
}

# Directories that must never appear in file listings / exports:
# build output and installed dependencies would flood the editor.
EXCLUDED_DIRS = {"node_modules", "dist", ".git", "__pycache__"}


def _is_excluded(relative_path) -> bool:
    return any(part in EXCLUDED_DIRS for part in relative_path.parts)


class FileService:

    @staticmethod
    def get_project_path(project_id: str) -> Path:
        project_path = (WORKSPACE_DIR / project_id).resolve()
        workspace = WORKSPACE_DIR.resolve()

        if workspace not in project_path.parents:
            raise ValueError("Invalid project ID.")

        project_path.mkdir(
            parents=True,
            exist_ok=True
        )

        return project_path

    @staticmethod
    def safe_path(project_id: str, relative_path: str) -> Path:
        project_path = FileService.get_project_path(project_id)

        target = (
            project_path / relative_path
        ).resolve()

        if target.parent != project_path and project_path not in target.parents:
            raise ValueError("Invalid file path.")

        if target.name in BLOCKED_FILES:
            raise ValueError(
                f"Writing {target.name} is not allowed."
            )

        return target

    @staticmethod
    def write_file(
        project_id: str,
        relative_path: str,
        content: str
    ):
        target = FileService.safe_path(
            project_id,
            relative_path
        )

        target.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        target.write_text(
            content,
            encoding="utf-8"
        )

    @staticmethod
    def read_file(
        project_id: str,
        relative_path: str
    ) -> str:
        target = FileService.safe_path(
            project_id,
            relative_path
        )

        if not target.exists():
            raise FileNotFoundError(
                f"File not found: {relative_path}"
            )

        return target.read_text(
            encoding="utf-8"
        )

    @staticmethod
    def list_files(project_id: str) -> list[str]:
        project_path = FileService.get_project_path(
            project_id
        )

        files = []

        for path in project_path.rglob("*"):
            if path.is_file() and not _is_excluded(path.relative_to(project_path)):
                files.append(
                    str(path.relative_to(project_path)).replace("\\", "/")
                )

        return sorted(files)

    @staticmethod
    def read_all_files(
        project_id: str,
        max_file_size: int = 15000
    ) -> dict:
        project_path = FileService.get_project_path(
            project_id
        )

        result = {}

        for path in project_path.rglob("*"):
            if not path.is_file():
                continue

            relative = path.relative_to(project_path)

            if _is_excluded(relative):
                continue

            if path.stat().st_size > max_file_size:
                continue

            try:
                result[
                    str(relative).replace("\\", "/")
                ] = path.read_text(
                    encoding="utf-8"
                )
            except UnicodeDecodeError:
                continue

        return result