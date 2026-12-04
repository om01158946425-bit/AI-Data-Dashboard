"""Keeps the original uploaded file. The stored name is generated, never taken from the user."""
import os
import uuid

from app.core.config import UPLOAD_DIR

ALLOWED_EXT = {"csv", "xlsx"}


def save_original(workspace_id: str, data: bytes, ext: str) -> str:
    if ext not in ALLOWED_EXT:
        raise ValueError("unsupported extension")
    folder = os.path.join(UPLOAD_DIR, workspace_id)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{uuid.uuid4().hex}.{ext}")
    with open(path, "wb") as f:
        f.write(data)
    return path


def delete_original(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass
