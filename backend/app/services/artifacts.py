"""Files attached to one occurrence."""

import re
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import scope
from ..config import get_settings
from ..deps import Ctx
from ..errors import AppError
from ..models import Artifact
from ..schemas import ArtifactIn
from ..storage import get_storage

BLOCKED_EXTENSIONS = frozenset({
    ".svg", ".svgz", ".html", ".htm", ".xhtml", ".xml",
    ".js", ".mjs", ".exe", ".bat", ".ps1", ".sh",
})
BLOCKED_MIME_TYPES = frozenset({
    "image/svg+xml", "text/html", "application/xhtml+xml",
    "text/xml", "application/xml", "application/javascript",
})
_UNSAFE_NAME_CHARS = re.compile(r'[\x00-\x1f\x7f\\/";\u202a-\u202e\u2066-\u2069\u200b-\u200f]')


def _clean_name(name: str) -> str:
    return _UNSAFE_NAME_CHARS.sub("_", name).strip()[:255] or "file"


def _validate_file_kind(file_name: str, file_type: str) -> str:
    clean = _clean_name(file_name)
    ext = Path(clean).suffix.lower()
    mime = file_type.split(";", 1)[0].strip().lower() or "application/octet-stream"
    if ext in BLOCKED_EXTENSIONS or mime in BLOCKED_MIME_TYPES:
        raise AppError(422, f"File type not allowed: {ext or mime}")
    return mime


def upload_url(db: Session, ctx: Ctx, occurrence_id, size: int, file_name: str = "") -> dict:
    occ, _ = scope.team_occurrence(db, ctx.team.id, occurrence_id)
    if file_name:
        _validate_file_kind(file_name, "")
    limit = get_settings().max_upload_bytes
    if size > limit:
        raise AppError(413, f"Files can be up to {limit // (1024 * 1024)} MB")
    key = f"occ/{occ.id}/{uuid.uuid4().hex}"
    return {"storage_key": key, **get_storage().upload_target(key, limit)}


def register(db: Session, ctx: Ctx, occurrence_id, data: ArtifactIn) -> Artifact:
    occ, _ = scope.team_occurrence(db, ctx.team.id, occurrence_id)
    if not data.storage_key.startswith(f"occ/{occ.id}/"):
        raise AppError(422, "That file does not belong to this work")
    file_name = _clean_name(data.file_name)
    file_type = _validate_file_kind(file_name, data.file_type)
    size = get_storage().size(data.storage_key)
    if size is None:
        raise AppError(422, "The file was not uploaded")
    if size > get_settings().max_upload_bytes:
        get_storage().delete(data.storage_key)  # a signed link can't cap the size, so clean up here
        raise AppError(413, "The file is too large")
    if db.scalar(select(Artifact.id).where(Artifact.storage_key == data.storage_key)):
        raise AppError(409, "That file is already added")
    art = Artifact(occurrence_id=occ.id, uploaded_by=ctx.user.id,
                   file_name=file_name, file_type=file_type, size=size,
                   storage_key=data.storage_key)
    db.add(art)
    db.commit()
    return art


def download_link(db: Session, ctx: Ctx, artifact_id, inline: bool) -> str:
    art = scope.team_artifact(db, ctx.team.id, artifact_id)
    return get_storage().download_url(art.storage_key, art.file_name, art.file_type, inline)
