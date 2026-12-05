"""
S3/MinIO storage client with async support.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator, List, Optional, BinaryIO
import aioboto3
from botocore.config import Config

from app.config import get_settings

settings = get_settings()


# Session cache
_session = None


def get_s3_session():
    """Get or create aioboto3 session."""
    global _session
    if _session is None:
        _session = aioboto3.Session()
    return _session


@asynccontextmanager
async def get_s3_client() -> AsyncGenerator:
    """Get async S3 client."""
    session = get_s3_session()
    config = Config(
        retries={"max_attempts": 3, "mode": "adaptive"},
        connect_timeout=10,
        read_timeout=30,
    )

    async with session.client(
        "s3",
        endpoint_url=settings.s3_endpoint,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
        config=config,
        use_ssl=settings.s3_use_ssl,
    ) as client:
        yield client


async def generate_presigned_urls(
    client,
    bucket: str,
    key: str,
    num_parts: int,
    expires_in: int = 3600,
) -> tuple[List[str], str]:
    """Generate presigned URLs for multipart upload."""
    # Create multipart upload
    response = await client.create_multipart_upload(
        Bucket=bucket,
        Key=key,
    )
    upload_id = response["UploadId"]

    # Generate presigned URL for each part
    urls = []
    for part_number in range(1, num_parts + 1):
        url = await client.generate_presigned_url(
            "upload_part",
            Params={
                "Bucket": bucket,
                "Key": key,
                "UploadId": upload_id,
                "PartNumber": part_number,
            },
            ExpiresIn=expires_in,
        )
        urls.append(url)

    return urls, upload_id


async def complete_multipart_upload(
    client,
    bucket: str,
    key: str,
    upload_id: str,
    parts: List[dict],
) -> dict:
    """Complete multipart upload."""
    response = await client.complete_multipart_upload(
        Bucket=bucket,
        Key=key,
        UploadId=upload_id,
        MultipartUpload={"Parts": parts},
    )
    return response


async def abort_multipart_upload(
    client,
    bucket: str,
    key: str,
    upload_id: str,
) -> None:
    """Abort multipart upload."""
    await client.abort_multipart_upload(
        Bucket=bucket,
        Key=key,
        UploadId=upload_id,
    )


async def upload_file(
    client,
    bucket: str,
    key: str,
    file_obj: BinaryIO,
    content_type: Optional[str] = None,
) -> dict:
    """Upload a file to S3."""
    extra_args = {}
    if content_type:
        extra_args["ContentType"] = content_type

    response = await client.upload_fileobj(file_obj, bucket, key, ExtraArgs=extra_args)
    return response


async def download_file(
    client,
    bucket: str,
    key: str,
    file_obj: BinaryIO,
) -> None:
    """Download a file from S3."""
    await client.download_fileobj(bucket, key, file_obj)


async def get_file_bytes(client, bucket: str, key: str) -> bytes:
    """Get file content as bytes."""
    response = await client.get_object(Bucket=bucket, Key=key)
    async with response["Body"] as stream:
        return await stream.read()


async def delete_file(client, bucket: str, key: str) -> None:
    """Delete a file from S3."""
    await client.delete_object(Bucket=bucket, Key=key)


async def list_files(client, bucket: str, prefix: str = "") -> List[dict]:
    """List files in S3 bucket with prefix."""
    paginator = client.get_paginator("list_objects_v2")
    files = []
    async for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        if "Contents" in page:
            files.extend(page["Contents"])
    return files


async def file_exists(client, bucket: str, key: str) -> bool:
    """Check if file exists in S3."""
    try:
        await client.head_object(Bucket=bucket, Key=key)
        return True
    except Exception:
        return False


async def get_file_metadata(client, bucket: str, key: str) -> Optional[dict]:
    """Get file metadata from S3."""
    try:
        response = await client.head_object(Bucket=bucket, Key=key)
        return {
            "content_length": response.get("ContentLength"),
            "content_type": response.get("ContentType"),
            "last_modified": response.get("LastModified"),
            "etag": response.get("ETag"),
            "metadata": response.get("Metadata", {}),
        }
    except Exception:
        return None