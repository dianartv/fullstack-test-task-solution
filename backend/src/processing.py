from collections.abc import Callable

from src.database import async_session_maker
from src.metadata import extract_metadata
from src.models import Alert, StoredFile
from src.scanning import find_threat_reasons
from src.storage import get_stored_path


async def scan_file_for_threats(file_id: str, enqueue_metadata: Callable[[str], None] | None = None) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        file_item.processing_status = "processing"
        reasons = find_threat_reasons(
            original_name=file_item.original_name,
            mime_type=file_item.mime_type,
            size=file_item.size,
        )
        file_item.scan_status = "suspicious" if reasons else "clean"
        file_item.scan_details = ", ".join(reasons) if reasons else "no threats found"
        file_item.requires_attention = bool(reasons)
        await session.commit()

    if enqueue_metadata:
        enqueue_metadata(file_id)


async def extract_file_metadata(file_id: str, enqueue_alert: Callable[[str], None] | None = None) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        stored_path = get_stored_path(file_item.stored_name)
        if not stored_path.exists():
            file_item.processing_status = "failed"
            file_item.scan_status = file_item.scan_status or "failed"
            file_item.scan_details = "stored file not found during metadata extraction"
            await session.commit()
            if enqueue_alert:
                enqueue_alert(file_id)
            return

        file_item.metadata_json = extract_metadata(file_item, stored_path)
        file_item.processing_status = "processed"
        await session.commit()

    if enqueue_alert:
        enqueue_alert(file_id)


async def send_file_alert(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        if file_item.processing_status == "failed":
            alert = Alert(file_id=file_id, level="critical", message="File processing failed")
        elif file_item.requires_attention:
            alert = Alert(
                file_id=file_id,
                level="warning",
                message=f"File requires attention: {file_item.scan_details}",
            )
        else:
            alert = Alert(file_id=file_id, level="info", message="File processed successfully")

        session.add(alert)
        await session.commit()
