import os
import io
from minio import Minio

from minio.error import S3Error

MINIO_URL = os.getenv("MINIO_URL", "minio:9000")
MINIO_ROOT_USER = os.getenv("MINIO_ROOT_USER", "minioadmin")
MINIO_ROOT_PASSWORD = os.getenv("MINIO_ROOT_PASSWORD", "minioadminpassword")
BUCKET_NAME = os.getenv("MINIO_BUCKET_NAME", "documents")

# Initialize MinIO client
minio_client = Minio(
    MINIO_URL,
    access_key=MINIO_ROOT_USER,
    secret_key=MINIO_ROOT_PASSWORD,
    secure=False  # Local Docker isn't using HTTPS
)

def ensure_bucket():
    """Creates the bucket if it doesn't exist."""
    try:
        if not minio_client.bucket_exists(BUCKET_NAME):
            minio_client.make_bucket(BUCKET_NAME)
    except S3Error as err:
        if err.code != "BucketAlreadyOwnedByYou" and err.code != "BucketAlreadyExists":
            raise

def upload_to_minio(file_key: str, file_bytes: bytes, content_type: str):
    """Executes the Claim-Check storage step."""
    ensure_bucket()
    minio_client.put_object(
        bucket_name=BUCKET_NAME,
        object_name=file_key,
        data=io.BytesIO(file_bytes),
        length=len(file_bytes),
        content_type=content_type
    )

def download_from_minio(file_key: str, destination_path: str):
    """Downloads a file from MinIO to a temporary local path."""
    minio_client.fget_object(
        bucket_name=BUCKET_NAME,
        object_name=file_key,
        file_path=destination_path
    )