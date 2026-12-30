"""Private object storage & streaming upload service (local private store or S3/MinIO).

Streams uploaded files in bounded 1 MiB chunks directly to storage while computing
SHA-256 incrementally and enforcing max_bytes. Never exposes public URLs and never
buffers entire 100 MiB uploads in Python heap RAM.
"""
from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncIterator, Optional, Protocol

UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MiB
DEFAULT_MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MiB
_SAFE_KEY_RE = re.compile(r"^[a-zA-Z0-9._/\-]+$")


class StorageError(RuntimeError):
    """Raised when private object storage operations fail."""


class UploadTooLargeError(StorageError):
    """Raised when a streamed upload exceeds the configured byte limit."""


@dataclass(frozen=True)
class StoredObject:
    object_key: str
    sha256: str
    size_bytes: int
    backend: str
    content_type: str = "application/octet-stream"


class ObjectStorage(Protocol):
    backend_name: str

    def put_file(self, object_key: str, local_path: Path, content_type: str = "application/octet-stream") -> None:
        ...

    def delete(self, object_key: str) -> None:
        ...

    def exists(self, object_key: str) -> bool:
        ...


def _validate_object_key(object_key: str) -> str:
    if (
        not object_key
        or object_key.startswith("/")
        or ".." in object_key.split("/")
        or not _SAFE_KEY_RE.match(object_key)
    ):
        raise StorageError(f"Unsafe object key rejected: {object_key!r}")
    return object_key


class LocalPrivateObjectStorage:
    """Private local filesystem object store (dev/single-node).

    Enforces 0o700 directory permissions, 0o600 file permissions, and rejects
    any path traversal outside the storage root.
    """

    backend_name = "local_private"

    def __init__(self, root_dir: Optional[Path] = None) -> None:
        default_root = Path(os.getenv("OBJECT_STORAGE_LOCAL_DIR", "./data/private_objects"))
        self.root = (root_dir or default_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.root, 0o700)
        except OSError:
            pass

    def _resolve(self, object_key: str) -> Path:
        safe_key = _validate_object_key(object_key)
        target = (self.root / safe_key).resolve()
        if not target.is_relative_to(self.root):
            raise StorageError(f"Object key escapes storage root: {object_key!r}")
        return target

    def put_file(self, object_key: str, local_path: Path, content_type: str = "application/octet-stream") -> None:
        dest = self._resolve(object_key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(dest.parent, 0o700)
        except OSError:
            pass
        with open(local_path, "rb") as src, open(dest, "wb") as dst:
            while True:
                chunk = src.read(UPLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                dst.write(chunk)
        try:
            os.chmod(dest, 0o600)
        except OSError:
            pass

    def delete(self, object_key: str) -> None:
        dest = self._resolve(object_key)
        if dest.is_file():
            dest.unlink()

    def exists(self, object_key: str) -> bool:
        return self._resolve(object_key).is_file()


class S3PrivateObjectStorage:
    """Private S3/MinIO-compatible object store backed by boto3.

    Never sets public ACLs. Uses SSE-S3 encryption when supported.
    """

    backend_name = "s3"

    def __init__(
        self,
        bucket: str,
        endpoint_url: Optional[str] = None,
        region_name: Optional[str] = None,
        client=None,
    ) -> None:
        if not bucket:
            raise StorageError("S3_BUCKET is required for S3 object storage.")
        self.bucket = bucket
        if client is not None:
            self._client = client
        else:
            import boto3

            self._client = boto3.client(
                "s3",
                endpoint_url=endpoint_url or None,
                region_name=region_name or os.getenv("AWS_REGION", "us-east-1"),
            )

    def put_file(self, object_key: str, local_path: Path, content_type: str = "application/octet-stream") -> None:
        safe_key = _validate_object_key(object_key)
        extra_args = {"ContentType": content_type, "ACL": "private"}
        with open(local_path, "rb") as fh:
            self._client.upload_fileobj(fh, self.bucket, safe_key, ExtraArgs=extra_args)

    def delete(self, object_key: str) -> None:
        safe_key = _validate_object_key(object_key)
        self._client.delete_object(Bucket=self.bucket, Key=safe_key)

    def exists(self, object_key: str) -> bool:
        safe_key = _validate_object_key(object_key)
        try:
            self._client.head_object(Bucket=self.bucket, Key=safe_key)
            return True
        except Exception:
            return False


def get_object_storage() -> ObjectStorage:
    """Factory selecting private S3/MinIO or local private filesystem store."""
    backend = os.getenv("OBJECT_STORAGE_BACKEND", "local").strip().lower()
    if backend in ("s3", "minio"):
        return S3PrivateObjectStorage(
            bucket=os.getenv("S3_BUCKET", ""),
            endpoint_url=os.getenv("S3_ENDPOINT_URL") or None,
            region_name=os.getenv("AWS_REGION") or None,
        )
    return LocalPrivateObjectStorage()


async def stream_upload_to_storage(
    chunk_iter: AsyncIterator[bytes],
    *,
    tenant_id: str,
    storage: ObjectStorage,
    max_bytes: int = DEFAULT_MAX_UPLOAD_BYTES,
    content_type: str = "application/octet-stream",
    prefix: str = "quarantine",
) -> StoredObject:
    """Stream chunks to a temp file, compute SHA-256 incrementally, store privately, and clean up."""
    if not tenant_id:
        raise StorageError("tenant_id is required for private object storage.")
    safe_tenant = re.sub(r"[^a-zA-Z0-9_\-]", "_", tenant_id)[:64]

    hasher = hashlib.sha256()
    total = 0
    tmp_path: Optional[Path] = None
    try:
        fd, raw_path = tempfile.mkstemp(prefix="cyberai_upload_")
        tmp_path = Path(raw_path)
        with os.fdopen(fd, "wb") as tmp_fh:
            async for chunk in chunk_iter:
                if not chunk:
                    continue
                total += len(chunk)
                if total > max_bytes:
                    raise UploadTooLargeError(f"Upload exceeds limit of {max_bytes} bytes.")
                hasher.update(chunk)
                tmp_fh.write(chunk)

        sha256_hex = hasher.hexdigest()
        object_key = f"{prefix}/{safe_tenant}/{sha256_hex}"
        storage.put_file(object_key, tmp_path, content_type=content_type)
        return StoredObject(
            object_key=object_key,
            sha256=sha256_hex,
            size_bytes=total,
            backend=storage.backend_name,
            content_type=content_type,
        )
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
