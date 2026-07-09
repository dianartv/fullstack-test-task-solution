import mimetypes
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from src.database import async_session_maker
from src.models import Alert, StoredFile
from src.repositories import (
    add_alert,
    add_file,
    delete_file as delete_file_record,
    get_file as get_file_record,
    list_alerts as list_alert_records,
    list_files as list_file_records,
    update_file_title,
)
from src.storage import STORAGE_DIR, build_stored_name, delete_stored_file, get_stored_path, save_upload_file


async def list_files() -> list[StoredFile]:
    async with async_session_maker() as session:
        return await list_file_records(session)


async def list_alerts() -> list[Alert]:
    async with async_session_maker() as session:
        return await list_alert_records(session)


async def get_file(file_id: str) -> StoredFile:
    async with async_session_maker() as session:
        file_item = await get_file_record(session, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return file_item


async def create_file(title: str, upload_file: UploadFile) -> StoredFile:
    file_id = str(uuid4())
    stored_name = build_stored_name(file_id, upload_file.filename)
    size = await save_upload_file(upload_file, stored_name)
    if not size:
        delete_stored_file(stored_name)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

    file_item = StoredFile(
        id=file_id,
        title=title,
        original_name=upload_file.filename or stored_name,
        stored_name=stored_name,
        mime_type=upload_file.content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream",
        size=size,
        processing_status="uploaded",
    )
    async with async_session_maker() as session:
        return await add_file(session, file_item)


async def update_file(file_id: str, title: str) -> StoredFile:
    async with async_session_maker() as session:
        file_item = await get_file_record(session, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return await update_file_title(session, file_item, title)


async def delete_file(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await get_file_record(session, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        delete_stored_file(file_item.stored_name)
        await delete_file_record(session, file_item)


async def get_file_path(file_id: str):
    file_item = await get_file(file_id)
    stored_path = get_stored_path(file_item.stored_name)
    if not stored_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    return file_item, stored_path


async def create_alert(file_id: str, level: str, message: str) -> Alert:
    alert = Alert(file_id=file_id, level=level, message=message)
    async with async_session_maker() as session:
        return await add_alert(session, alert)
