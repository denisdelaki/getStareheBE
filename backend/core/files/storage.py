"""S3-compatible presigned upload and download storage service (MinIO and AWS S3)."""

import logging
from typing import Any

import boto3
from botocore.config import Config
from django.conf import settings

logger = logging.getLogger("starehe.files")


def _get_s3_client() -> Any:
    """Initializes a boto3 S3 client with configured endpoint and credentials."""
    endpoint_url = getattr(settings, "AWS_S3_ENDPOINT_URL", None)
    access_key = getattr(settings, "AWS_ACCESS_KEY_ID", "minioadmin")
    secret_key = getattr(settings, "AWS_SECRET_ACCESS_KEY", "minioadmin")

    return boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def generate_presigned_upload_url(
    object_key: str,
    content_type: str,
    expires_in_seconds: int = 900,
    bucket_name: str | None = None,
) -> dict[str, Any]:
    """
    Generates a pre-signed URL allowing client-side direct PUT uploads to MinIO/S3.
    Returns:
        { "uploadUrl": "https://...", "objectKey": "...", "expiresIn": 900 }
    """
    bucket = bucket_name or getattr(settings, "AWS_STORAGE_BUCKET_NAME", "getstarehe-assets")
    client = _get_s3_client()

    try:
        url = client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": bucket,
                "Key": object_key,
                "ContentType": content_type,
            },
            ExpiresIn=expires_in_seconds,
            HttpMethod="PUT",
        )
        return {
            "uploadUrl": url,
            "objectKey": object_key,
            "bucket": bucket,
            "expiresIn": expires_in_seconds,
        }
    except Exception as exc:
        logger.error("Failed to generate presigned upload URL for %s: %s", object_key, exc)
        raise


def generate_presigned_download_url(
    object_key: str,
    expires_in_seconds: int = 3600,
    bucket_name: str | None = None,
) -> str:
    """Generates a pre-signed GET URL for temporary secure access to private assets."""
    bucket = bucket_name or getattr(settings, "AWS_STORAGE_BUCKET_NAME", "getstarehe-assets")
    client = _get_s3_client()

    try:
        url = client.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": bucket,
                "Key": object_key,
            },
            ExpiresIn=expires_in_seconds,
            HttpMethod="GET",
        )
        return str(url)
    except Exception as exc:
        logger.error("Failed to generate presigned download URL for %s: %s", object_key, exc)
        raise
