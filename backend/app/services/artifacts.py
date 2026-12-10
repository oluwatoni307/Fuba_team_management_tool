"""Files attached to one occurrence."""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import scope
from ..config import get_settings
from ..deps import Ctx
from ..errors import AppError
from ..models import Artifact
from ..schemas import ArtifactIn
from ..storage import get_storage


def _clean_name(name: str) -> str:
    return re.sub(r"[\x00-\x1f\\/]", "_", name).strip()[:255] or "file"


def upload_url(db: Session, ctx: Ctx, occurrence_id, size: int) -> dict:
    occ, _ = scope.team_occurrence(db, ctx.team.id, occurrence_id)
    limit = get_settings().max_upload_bytes
    if size > limit:
        raise AppError(413, f"Files can be up to {limit // (1024 * 1024)} MB")
    key = f"occ/{occ.id}/{uuid.uuid4().hex}"
    return {"storage_key": key, **get_storage().upload_target(key, limit)}


def register(db: Session, ctx: Ctx, occurrence_id, data: ArtifactIn) -> Artifact:
    occ, _ = scope.team_occurrence(db, ctx.team.id, occurrence_id)
    if not data.storage_key.startswith(f"occ/{occ.id}/"):
        raise AppError(422, "That file does not belong to this work")
    size = get_storage().size(data.storage_key)
    if size is None:
        raise AppError(422, "The file was not uploaded")
    if size > get_settings().max_upload_bytes:
        get_storage().delete(data.storage_key)  # a signed link can't cap the size, so clean up here
        raise AppError(413, "The file is too large")
    if db.scalar(select(Artifact.id).where(Artifact.storage_key == data.storage_key)):
        raise AppError(409, "That file is already added")
    art = Artifact(occurrence_id=occ.id, uploaded_by=ctx.user.id,
                   file_name=_clean_name(data.file_name),
                   file_type=data.file_type.lower(), size=size,
                   storage_key=data.storage_key)
    db.add(art)
    db.commit()
    return art


def download_link(db: Session, ctx: Ctx, artifact_id, inline: bool) -> str:
    art = scope.team_artifact(db, ctx.team.id, artifact_id)
    return get_storage().download_url(art.storage_key, art.file_name, art.file_type, inline)
