import pytest

from src import storage

from tests.conftest import FakeUploadFile


@pytest.mark.asyncio
async def test_save_upload_file_writes_file_by_chunks(monkeypatch, tmp_path):
    upload = FakeUploadFile("chunked.txt", b"abcdefgh", "text/plain")
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path)

    size = await storage.save_upload_file(upload, "stored.txt", chunk_size=4)

    assert size == 8
    assert (tmp_path / "stored.txt").read_bytes() == b"abcdefgh"
    assert upload.read_sizes == [4, 4, 4]
