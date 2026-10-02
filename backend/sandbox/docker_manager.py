# backend/sandbox/docker_manager.py

import os
import subprocess
from pathlib import Path

from sandbox.limits import DEFAULT_LIMITS


class DockerManager:
    """
    Handles isolated execution of generated projects.

    Important:
    Generated code is executed inside Docker, not directly
    inside the Flask process.
    """

    def __init__(self):
        self.image = os.getenv(
            "SANDBOX_IMAGE",
            "ai-builder-node:latest"
        )

        self.timeout = int(
            os.getenv(
                "SANDBOX_TIMEOUT",
                str(DEFAULT_LIMITS["timeout"])
            )
        )

    def docker_available(self) -> bool:
        """Check whether Docker is installed and accessible."""

        try:
            result = subprocess.run(
                ["docker", "info"],
                capture_output=True,
                text=True,
                timeout=10
            )

            return result.returncode == 0

        except (
            FileNotFoundError,
            subprocess.TimeoutExpired
        ):
            return False

    def build_project(
        self,
        project_path: Path
    ) -> dict:
        """
        Build a generated Node/React project inside Docker.
        """

        project_path = project_path.resolve()

        # Honour SANDBOX_ENABLED=False
        if os.getenv("SANDBOX_ENABLED", "true").lower() == "false":
            return {
                "success": True,
                "status": "skipped",
                "message": "Sandbox is disabled (SANDBOX_ENABLED=False)."
            }

        if not project_path.exists():
            return {
                "success": False,
                "status": "failed",
                "message": "Project directory does not exist."
            }

        if not self.docker_available():
            return {
                "success": False,
                "status": "docker_unavailable",
                "message": "Docker is not available."
            }

        command = [
            "docker",
            "run",

            # Delete container after completion
            "--rm",

            # Network mode (allow network for npm install, default bridge)
            "--network",
            os.getenv("SANDBOX_NETWORK", "bridge"),

            # Resource limits
            "--memory",
            DEFAULT_LIMITS["memory"],

            "--cpus",
            DEFAULT_LIMITS["cpus"],

            "--pids-limit",
            DEFAULT_LIMITS["pids_limit"],

            # Remove Linux capabilities
            "--cap-drop",
            "ALL",

            # Prevent privilege escalation
            "--security-opt",
            "no-new-privileges",

            # Temporary writable directory
            "--tmpfs",
            f"/tmp:rw,nosuid,size={DEFAULT_LIMITS['tmpfs_size']}",

            # Mount project directory with read-write access for node_modules and dist
            "-v",
            f"{project_path}:/app:rw",

            # Working directory
            "-w",
            "/app",

            # Container image
            self.image,

            # Command
            "sh",
            "-c",

            """
            npm install --ignore-scripts &&
            npm run build
            """
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )

            output = (
                result.stdout
                + "\n"
                + result.stderr
            ).strip()

            if result.returncode == 0:
                return {
                    "success": True,
                    "status": "passed",
                    "message": "Project built successfully.",
                    "output": output[-10000:]
                }

            return {
                "success": False,
                "status": "failed",
                "message": "Project build failed.",
                "output": output[-10000:]
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "status": "timeout",
                "message": "Sandbox execution timed out."
            }

        except Exception as error:
            return {
                "success": False,
                "status": "error",
                "message": str(error)
            }