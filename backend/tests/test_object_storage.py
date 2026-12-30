"""Unit tests for private object storage and bounded streaming uploads."""
import hashlib

import pytest

from app.services.object_storage import (
    LocalPrivateObjectStorage,
    StorageError,
    UploadTooLargeError,
    stream_upload_to_storage,
)


async def _chunks(items):
    for item in items:
        yield item


@pytest.mark.asyncio
async def test_stream_upload_stores_privately_and_computes_sha256(tmp_path):
    store = LocalPrivateObjectStorage(root_dir=tmp_path)
    data = [b"hello ", b"cyberai ", b"storage!"]
    expected = hashlib.sha256(b"".join(data)).hexdigest()

    stored = await stream_upload_to_storage(
        _chunks(data),
        tenant_id="tenant-alpha",
        storage=store,
        max_bytes=1024,
    )
    assert stored.sha256 == expected
    assert stored.size_bytes == len(b"".join(data))
    assert stored.backend == "local_private"
    assert store.exists(stored.object_key)
    store.delete(stored.object_key)
    assert not store.exists(stored.object_key)


@pytest.mark.asyncio
async def test_stream_upload_rejects_oversize_file(tmp_path):
    store = LocalPrivateObjectStorage(root_dir=tmp_path)
    with pytest.raises(UploadTooLargeError):
        await stream_upload_to_storage(
            _chunks([b"a" * 600, b"b" * 600]),
            tenant_id="tenant-alpha",
            storage=store,
            max_bytes=1000,
        )


def test_local_storage_rejects_path_traversal(tmp_path):
    store = LocalPrivateObjectStorage(root_dir=tmp_path)
    with pytest.raises(StorageError):
        store.exists("../etc/passwd")
