import os
import sys
from pathlib import Path

import pytest


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault("POSTGRES_USER", "postgres")
os.environ.setdefault("POSTGRES_PASSWORD", "postgres")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("PGPORT", "5432")
os.environ.setdefault("POSTGRES_DB", "test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")


class FakeSession:
    def __init__(self, records=None):
        self.records = records or {}
        self.added = []
        self.deleted = []
        self.commits = 0
        self.refreshed = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def get(self, model, item_id):
        return self.records.get((model, item_id))

    def add(self, item):
        self.added.append(item)

    async def commit(self):
        self.commits += 1

    async def refresh(self, item):
        self.refreshed.append(item)

    async def delete(self, item):
        self.deleted.append(item)


class FakeUploadFile:
    def __init__(self, filename, content, content_type="text/plain"):
        self.filename = filename
        self._content = content
        self.content_type = content_type
        self._position = 0
        self.read_sizes = []

    async def read(self, size=-1):
        self.read_sizes.append(size)
        if size is None or size < 0:
            chunk = self._content[self._position :]
            self._position = len(self._content)
            return chunk

        start = self._position
        end = min(start + size, len(self._content))
        self._position = end
        return self._content[start:end]


class DelayedTask:
    def __init__(self):
        self.calls = []

    def delay(self, *args, **kwargs):
        self.calls.append((args, kwargs))


@pytest.fixture
def fake_session():
    return FakeSession()
