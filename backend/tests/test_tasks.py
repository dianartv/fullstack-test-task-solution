import pytest

from src import tasks
from src.models import Alert, StoredFile

from tests.conftest import DelayedTask, FakeSession


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("original_name", "mime_type", "size", "expected_status", "expected_reasons"),
    [
        ("readme.txt", "text/plain", 10, "clean", []),
        ("script.sh", "text/x-shellscript", 10, "suspicious", ["suspicious extension .sh"]),
        (
            "report.pdf",
            "text/plain",
            11 * 1024 * 1024,
            "suspicious",
            ["file is larger than 10 MB", "pdf extension does not match mime type"],
        ),
    ],
)
async def test_scan_file_for_threats_sets_scan_result(
    monkeypatch,
    original_name,
    mime_type,
    size,
    expected_status,
    expected_reasons,
):
    file_item = StoredFile(
        id="file-1",
        title="File",
        original_name=original_name,
        stored_name="file-1",
        mime_type=mime_type,
        size=size,
        processing_status="uploaded",
    )
    session = FakeSession(records={(StoredFile, file_item.id): file_item})
    next_task = DelayedTask()
    monkeypatch.setattr(tasks, "async_session_maker", lambda: session)
    monkeypatch.setattr(tasks, "extract_file_metadata", next_task)

    await tasks._scan_file_for_threats(file_item.id)

    assert file_item.processing_status == "processing"
    assert file_item.scan_status == expected_status
    assert file_item.requires_attention is bool(expected_reasons)
    if expected_reasons:
        assert file_item.scan_details == ", ".join(expected_reasons)
    else:
        assert file_item.scan_details == "no threats found"
    assert session.commits == 1
    assert next_task.calls == [((file_item.id,), {})]


@pytest.mark.asyncio
async def test_extract_file_metadata_for_text_file(monkeypatch, tmp_path):
    stored_path = tmp_path / "file-1.txt"
    content = "line 1\nline 2\n"
    stored_path.write_text(content, encoding="utf-8")
    file_item = StoredFile(
        id="file-1",
        title="File",
        original_name="file.txt",
        stored_name=stored_path.name,
        mime_type="text/plain",
        size=len(content.encode("utf-8")),
        processing_status="processing",
    )
    session = FakeSession(records={(StoredFile, file_item.id): file_item})
    alert_task = DelayedTask()
    monkeypatch.setattr(tasks, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(tasks, "async_session_maker", lambda: session)
    monkeypatch.setattr(tasks, "send_file_alert", alert_task)

    await tasks._extract_file_metadata(file_item.id)

    assert file_item.metadata_json == {
        "extension": ".txt",
        "size_bytes": file_item.size,
        "mime_type": "text/plain",
        "line_count": 2,
        "char_count": len(content),
    }
    assert file_item.processing_status == "processed"
    assert session.commits == 1
    assert alert_task.calls == [((file_item.id,), {})]


@pytest.mark.asyncio
async def test_extract_file_metadata_marks_missing_file_as_failed(monkeypatch, tmp_path):
    file_item = StoredFile(
        id="file-1",
        title="File",
        original_name="missing.txt",
        stored_name="missing.txt",
        mime_type="text/plain",
        size=10,
        processing_status="processing",
    )
    session = FakeSession(records={(StoredFile, file_item.id): file_item})
    alert_task = DelayedTask()
    monkeypatch.setattr(tasks, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(tasks, "async_session_maker", lambda: session)
    monkeypatch.setattr(tasks, "send_file_alert", alert_task)

    await tasks._extract_file_metadata(file_item.id)

    assert file_item.processing_status == "failed"
    assert file_item.scan_status == "failed"
    assert file_item.scan_details == "stored file not found during metadata extraction"
    assert session.commits == 1
    assert alert_task.calls == [((file_item.id,), {})]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("processing_status", "requires_attention", "scan_details", "expected_level", "expected_message"),
    [
        ("failed", False, None, "critical", "File processing failed"),
        (
            "processed",
            True,
            "suspicious extension .sh",
            "warning",
            "File requires attention: suspicious extension .sh",
        ),
        ("processed", False, "no threats found", "info", "File processed successfully"),
    ],
)
async def test_send_file_alert_creates_expected_alert(
    monkeypatch,
    processing_status,
    requires_attention,
    scan_details,
    expected_level,
    expected_message,
):
    file_item = StoredFile(
        id="file-1",
        title="File",
        original_name="file.txt",
        stored_name="file-1.txt",
        mime_type="text/plain",
        size=10,
        processing_status=processing_status,
        scan_details=scan_details,
        requires_attention=requires_attention,
    )
    session = FakeSession(records={(StoredFile, file_item.id): file_item})
    monkeypatch.setattr(tasks, "async_session_maker", lambda: session)

    await tasks._send_file_alert(file_item.id)

    assert len(session.added) == 1
    alert = session.added[0]
    assert isinstance(alert, Alert)
    assert alert.file_id == file_item.id
    assert alert.level == expected_level
    assert alert.message == expected_message
    assert session.commits == 1
