import subprocess
from pathlib import Path

APP_VERSION = "1.0.0"
PROJECT_DIR = Path(__file__).resolve().parent.parent


def get_git_commit() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=PROJECT_DIR, capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


GIT_COMMIT = get_git_commit()
