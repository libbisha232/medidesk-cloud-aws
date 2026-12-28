import json
import re
from typing import Any
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.config import settings

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def get_s3_client():
    return boto3.client(
        "s3",
        region_name=settings.AWS_DEFAULT_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        endpoint_url=settings.LOCALSTACK_ENDPOINT,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def sanitize_filename(name: str) -> str:
    cleaned = _SAFE_NAME_RE.sub("_", name.strip()).strip("._")
    return cleaned or "file"


def upload_bytes(key: str, data: bytes, content_type: str) -> None:
    s3 = get_s3_client()
    s3.put_object(
        Bucket=settings.S3_BUCKET_NAME,
        Key=key,
        Body=data,
        ContentType=content_type,
    )


def generate_presigned_download_url(key: str, expires_in: int = 300) -> str:
    s3 = get_s3_client()
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.S3_BUCKET_NAME, "Key": key},
        ExpiresIn=expires_in,
    )


def get_json_object_if_exists(key: str) -> dict[str, Any] | None:
    s3 = get_s3_client()
    try:
        obj = s3.get_object(Bucket=settings.S3_BUCKET_NAME, Key=key)
        return json.loads(obj["Body"].read().decode("utf-8"))
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in ("NoSuchKey", "404", "NotFound"):
            return None
        raise


def delete_object_if_exists(key: str) -> None:
    s3 = get_s3_client()
    s3.delete_object(Bucket=settings.S3_BUCKET_NAME, Key=key)


def check_s3_health() -> bool:
    try:
        s3 = get_s3_client()
        s3.head_bucket(Bucket=settings.S3_BUCKET_NAME)
        return True
    except Exception:
        return False
