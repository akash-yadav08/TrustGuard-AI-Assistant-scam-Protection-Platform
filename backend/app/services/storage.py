"""Optional private S3 storage for uploaded screenshots.

Disabled unless STORE_UPLOADS=true and S3_BUCKET is set. Objects are written
private with server-side encryption; credentials come from the standard AWS
provider chain (IAM role on ECS/EC2), never from code.
"""
import logging
import uuid

from app.config import get_settings

log = logging.getLogger(__name__)


def store_upload(user_id: int, data: bytes, ext: str) -> str | None:
    s = get_settings()
    if not (s.store_uploads and s.s3_bucket):
        return None
    import boto3
    from botocore.exceptions import BotoCoreError, ClientError

    key = f"uploads/{user_id}/{uuid.uuid4().hex}.{ext}"
    try:
        boto3.client("s3", region_name=s.aws_region).put_object(
            Bucket=s.s3_bucket, Key=key, Body=data, ServerSideEncryption="AES256",
            ContentType=f"image/{'jpeg' if ext == 'jpg' else ext}")
        return key
    except (BotoCoreError, ClientError):
        log.exception("S3 upload failed")
        return None
