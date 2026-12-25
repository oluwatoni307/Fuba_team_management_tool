import os
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import Ctx, current_ctx, require_xhr
from ..errors import AppError
from ..policy import DOWNLOAD_LINK_SECONDS, UPLOAD_LINK_SECONDS
from ..schemas import ArtifactIn, UploadRequest
from ..security import read_blob
from ..services import artifacts
from ..storage import LocalStorage, get_storage

router = APIRouter(prefix="/api", tags=["files"])


@router.post("/occurrences/{occ_id}/artifacts/upload-url", dependencies=[Depends(require_xhr)])
def upload_url(occ_id: uuid.UUID, body: UploadRequest, ctx: Ctx = Depends(current_ctx),
               db: Session = Depends(get_db)):
    return artifacts.upload_url(db, ctx, occ_id, body.size, body.file_name)


@router.post("/occurrences/{occ_id}/artifacts", status_code=201, dependencies=[Depends(require_xhr)])
def add_artifact(occ_id: uuid.UUID, body: ArtifactIn, ctx: Ctx = Depends(current_ctx),
                 db: Session = Depends(get_db)):
    a = artifacts.register(db, ctx, occ_id, body)
    return {"id": a.id, "file_name": a.file_name, "file_type": a.file_type, "size": a.size}


@router.get("/artifacts/{artifact_id}/download")
def download(artifact_id: uuid.UUID, inline: bool = False,
             ctx: Ctx = Depends(current_ctx), db: Session = Depends(get_db)):
    """Checks the person may see the file, then sends them to a short-lived link."""
    url = artifacts.download_link(db, ctx, artifact_id, inline)
    return RedirectResponse(url, status_code=302, headers={"Cache-Control": "no-store"})


# Local-disk storage only: the signed links the app hands out point here.
@router.put("/storage/{token}")
async def local_put(token: str, request: Request):
    data = read_blob("storage", token, UPLOAD_LINK_SECONDS)
    store = get_storage()
    if not data or data.get("op") != "put" or not isinstance(store, LocalStorage):
        raise AppError(403, "This upload link is not valid")
    limit = min(data["max"], get_settings().max_upload_bytes)
    dest = store.path(data["key"])
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    written = 0
    try:
        with open(tmp, "wb") as f:
            async for chunk in request.stream():
                written += len(chunk)
                if written > limit:
                    raise AppError(413, "The file is too large")
                f.write(chunk)
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink()
    return {"ok": True}


@router.get("/storage/{token}")
def local_get(token: str):
    data = read_blob("storage", token, DOWNLOAD_LINK_SECONDS)
    store = get_storage()
    if not data or data.get("op") != "get" or not isinstance(store, LocalStorage):
        raise AppError(403, "This download link is not valid")
    path = store.path(data["key"])
    if not path.is_file():
        raise AppError(404, "Not found")
    kind = "inline" if data.get("inline") else "attachment"
    return FileResponse(
        path, media_type=data.get("type") or "application/octet-stream",
        filename=data["name"], content_disposition_type=kind,
        headers={"X-Content-Type-Options": "nosniff",
                 "Content-Security-Policy": "sandbox", "Cache-Control": "no-store"})
