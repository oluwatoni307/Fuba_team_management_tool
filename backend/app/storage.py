"""File storage. Local disk for development, S3-compatible (Supabase, R2, S3) for production.

Browsers upload and download directly through short-lived signed links.
"""

import os
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from .config import get_settings
from .policy import DOWNLOAD_LINK_SECONDS, INLINE_FILE_TYPES, UPLOAD_LINK_SECONDS
from .security import sign_blob

_BAD_DISP = re.compile(r'[\x00-\x1f\x7f\\/";\u202a-\u202e\u2066-\u2069\u200b-\u200f]')


def _clean_disp_name(name: str) -> str:
    return _BAD_DISP.sub("_", name).strip()[:255] or "file"


def content_disposition(name: str, inline: bool) -> str:
    clean = _clean_disp_name(name)
    ascii_name = clean.encode("ascii", "ignore").decode("ascii").strip() or "file"
    encoded = quote(clean, safe="")
    kind = "inline" if inline else "attachment"
    return f'{kind}; filename="{ascii_name}"; filename*=UTF-8\'\'{encoded}'


class LocalStorage:
    def __init__(self, root: str):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        if self.root not in p.parents:
            raise ValueError("bad key")
        return p

    def upload_target(self, key: str, max_bytes: int) -> dict:
        token = sign_blob("storage", {"op": "put", "key": key, "max": max_bytes})
        return {"method": "PUT", "url": f"/api/storage/{token}"}

    def download_url(self, key: str, name: str, content_type: str, inline: bool) -> str:
        safe = inline and content_type in INLINE_FILE_TYPES
        token = sign_blob("storage", {"op": "get", "key": key, "name": _clean_disp_name(name),
                                      "type": content_type if safe else "", "inline": safe})
        return f"/api/storage/{token}"

    def size(self, key: str) -> int | None:
        p = self.path(key)
        return p.stat().st_size if p.is_file() else None

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)


class S3Storage:
    """Any S3-compatible store: Supabase Storage, Cloudflare R2, AWS S3."""

    def __init__(self, bucket: str, endpoint: str, region: str):
        import boto3  # only needed when S3 is used
        from botocore.config import Config

        self.bucket = bucket
        self.client = boto3.client(
            "s3", endpoint_url=endpoint or None, region_name=region,
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}))

    def upload_target(self, key: str, max_bytes: int) -> dict:
        # The size limit cannot be signed into a PUT link, so register() checks it afterwards.
        url = self.client.generate_presigned_url(
            "put_object", Params={"Bucket": self.bucket, "Key": key}, ExpiresIn=UPLOAD_LINK_SECONDS)
        return {"method": "PUT", "url": url}

    def download_url(self, key: str, name: str, content_type: str, inline: bool) -> str:
        safe = inline and content_type in INLINE_FILE_TYPES
        disp = content_disposition(name, safe)
        return self.client.generate_presigned_url(
            "get_object", ExpiresIn=DOWNLOAD_LINK_SECONDS,
            Params={"Bucket": self.bucket, "Key": key, "ResponseContentDisposition": disp,
                    "ResponseContentType": content_type if safe else "application/octet-stream"})

    def size(self, key: str) -> int | None:
        try:
            return self.client.head_object(Bucket=self.bucket, Key=key)["ContentLength"]
        except Exception:
            return None

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)


@lru_cache
def get_storage():
    s = get_settings()
    if s.storage_backend == "s3":
        return S3Storage(s.s3_bucket, s.s3_endpoint, s.s3_region)
    return LocalStorage(os.path.abspath(s.storage_dir))
