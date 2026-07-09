import pytest
from fastapi import HTTPException

from src import service
from src import storage
from src.models import StoredFile

from tests.conftest import FakeSession, FakeUploadFile


@pytest.mark.asyncio
async def test_create_file_saves_upload_and_persists_record(monkeypatch, tmp_path):
    session = FakeSession()
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(service, "async_session_maker", lambda: session)

    file_item = await service.create_file(
        title="Contract",
        upload_file=FakeUploadFile("contract.txt", b"hello\nworld", "text/plain"),
    )

    assert file_item.title == "Contract"
    assert file_item.original_name == "contract.txt"
    assert file_item.mime_type == "text/plain"
    assert file_item.size == len(b"hello\nworld")
    assert file_item.processing_status == "uploaded"
    assert file_item.stored_name == f"{file_item.id}.txt"
    assert (tmp_path / file_item.stored_name).read_bytes() == b"hello\nworld"
    assert session.added == [file_item]
    assert session.commits == 1
    assert session.refreshed == [file_item]


@pytest.mark.asyncio
async def test_create_file_rejects_empty_upload(monkeypatch, tmp_path):
    session = FakeSession()
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(service, "async_session_maker", lambda: session)

    with pytest.raises(HTTPException) as exc_info:
        await service.create_file(
            title="Empty",
            upload_file=FakeUploadFile("empty.txt", b"", "text/plain"),
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "File is empty"
    assert session.added == []
    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
async def test_delete_file_removes_database_record_and_stored_file(monkeypatch, tmp_path):
    stored_path = tmp_path / "file-1.txt"
    stored_path.write_bytes(b"content")
    file_item = StoredFile(
        id="file-1",
        title="File",
        original_name="file.txt",
        stored_name=stored_path.name,
        mime_type="text/plain",
        size=7,
        processing_status="uploaded",
    )
    session = FakeSession(records={(StoredFile, file_item.id): file_item})
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(service, "async_session_maker", lambda: session)

    await service.delete_file(file_item.id)

    assert not stored_path.exists()
    assert session.deleted == [file_item]
    assert session.commits == 1


@pytest.mark.asyncio
async def test_get_file_raises_404_for_missing_record(monkeypatch):
    session = FakeSession()
    monkeypatch.setattr(service, "async_session_maker", lambda: session)

    with pytest.raises(HTTPException) as exc_info:
        await service.get_file("missing")

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "File not found"
