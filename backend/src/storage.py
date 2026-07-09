from pathlib import Path

from fastapi import UploadFile

from src.config import STORAGE_DIR


STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def build_stored_name(file_id: str, original_name: str | None) -> str:
    suffix = Path(original_name or "").suffix
    return f"{file_id}{suffix}"


def get_stored_path(stored_name: str) -> Path:
    return STORAGE_DIR / stored_name


async def save_upload_file(upload_file: UploadFile, stored_name: str) -> int:
    content = await upload_file.read()
    get_stored_path(stored_name).write_bytes(content)
    return len(content)


def delete_stored_file(stored_name: str) -> None:
    stored_path = get_stored_path(stored_name)
    if stored_path.exists():
        stored_path.unlink()
