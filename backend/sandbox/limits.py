# backend/sandbox/limits.py

DEFAULT_LIMITS = {
    "memory": "512m",
    "cpus": "1",
    "pids_limit": "100",
    "timeout": 60,
    "tmpfs_size": "64m",
}

# Maximum size allowed for a generated project file.
MAX_FILE_SIZE = 1 * 1024 * 1024  # 1 MB

# Maximum number of files in one generated project.
MAX_PROJECT_FILES = 200

# Maximum total project size.
MAX_PROJECT_SIZE = 20 * 1024 * 1024  # 20 MB