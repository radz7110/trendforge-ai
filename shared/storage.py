"""TrendForge AI — Storage abstraction layer.

Supports local filesystem and S3-compatible object storage.
"""

from pathlib import Path
from typing import Protocol

from shared.config import settings


class StorageBackend(Protocol):
    """Protocol for storage backends."""

    async def upload(self, key: str, data: bytes, content_type: str = "") -> str:
        """Upload data, return the URI/path."""
        ...

    async def download(self, key: str) -> bytes:
        """Download data by key."""
        ...

    async def delete(self, key: str) -> None:
        """Delete data by key."""
        ...

    async def exists(self, key: str) -> bool:
        """Check if a key exists."""
        ...


class LocalStorage:
    """Local filesystem storage backend for development."""

    def __init__(self, base_path: str | None = None) -> None:
        self.base_path = Path(base_path or settings.storage_local_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    async def upload(self, key: str, data: bytes, content_type: str = "") -> str:
        file_path = self.base_path / key
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(data)
        return str(file_path)

    async def download(self, key: str) -> bytes:
        file_path = self.base_path / key
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {key}")
        return file_path.read_bytes()

    async def delete(self, key: str) -> None:
        file_path = self.base_path / key
        if file_path.exists():
            file_path.unlink()

    async def exists(self, key: str) -> bool:
        return (self.base_path / key).exists()


class S3Storage:
    """S3-compatible object storage backend for production."""

    def __init__(self) -> None:
        import boto3  # lazy import

        self.client = boto3.client(
            "s3",
            region_name=settings.s3_region,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
        )
        self.bucket = settings.s3_bucket

    async def upload(self, key: str, data: bytes, content_type: str = "") -> str:
        extra_args = {"ContentType": content_type} if content_type else {}
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, **extra_args)
        return f"s3://{self.bucket}/{key}"

    async def download(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()

    async def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    async def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except self.client.exceptions.ClientError:
            return False


def get_storage() -> StorageBackend:
    """Factory function to return the configured storage backend."""
    backend = settings.storage_backend
    if backend == "local":
        return LocalStorage()
    elif backend == "s3":
        return S3Storage()
    else:
        raise ValueError(f"Unknown storage backend: {backend}")
