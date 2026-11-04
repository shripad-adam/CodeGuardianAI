"""Secure temporary file manager for sandboxed static analysis."""
import os
import tempfile
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

# Base sandbox directory for ephemeral code analysis placed outside the project
# tree so that file watchers (e.g. uvicorn --reload) are never triggered.
SANDBOX_DIR = Path(tempfile.gettempdir()) / "codeguardian_submissions"


def ensure_sandbox_dir() -> Path:
    """Ensure the temporary directory exists and return its path."""
    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)
    return SANDBOX_DIR


@asynccontextmanager
async def temporary_source_file(code: str, extension: str = ".txt"):
    """
    Context manager that writes submitted code to a temporary file
    and guarantees file cleanup upon exit.
    """
    sandbox = ensure_sandbox_dir()
    file_id = uuid.uuid4().hex
    # Ensure extension starts with a dot
    if not extension.startswith("."):
        extension = f".{extension}"
        
    temp_path = sandbox / f"inspect_{file_id}{extension}"
    
    try:
        with open(temp_path, "w", encoding="utf-8") as f:
            f.write(code)
        yield temp_path
    finally:
        try:
            if temp_path.exists():
                os.remove(temp_path)
        except OSError:
            pass
