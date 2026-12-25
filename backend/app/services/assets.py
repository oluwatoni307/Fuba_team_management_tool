"""Team asset library operations, scoped to the current team."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..errors import AppError
from ..models import Artifact, Asset, User
from ..schemas import AssetCreateIn, AssetPromoteIn, AssetUpdateIn


def _user_summary(user: User | None) -> dict | None:
    return {"id": user.id, "name": user.name, "email": user.email} if user else None


def _art_summary(art: Artifact | None) -> dict | None:
    if not art:
        return None
    return {"id": art.id, "file_name": art.file_name, "file_type": art.file_type, "size": art.size}


def _hydrate(db: Session, team_id: uuid.UUID, rows: list[Asset]) -> list[dict]:
    if not rows:
        return []
    people = {u.id: u for u in scope.team_users(db, team_id)}
    art_ids = {a.artifact_id for a in rows if a.artifact_id}
    arts = {a.id: a for a in db.scalars(select(Artifact).where(Artifact.id.in_(art_ids)))} if art_ids else {}
    rep_ids = {a.replaced_by_id for a in rows if a.replaced_by_id}
    reps = {r.id: r for r in db.scalars(scope.assets_query(team_id).where(Asset.id.in_(rep_ids)))} if rep_ids else {}
    out = []
    for a in rows:
        rep = reps.get(a.replaced_by_id) if a.replaced_by_id else None
        out.append({
            "id": a.id, "title": a.title, "category": a.category, "status": a.status,
            "owner": _user_summary(people.get(a.owner_id)), "usage_note": a.usage_note,
            "external_url": a.external_url,
            "artifact": _art_summary(arts.get(a.artifact_id) if a.artifact_id else None),
            "promoted_by": _user_summary(people.get(a.promoted_by_id) if a.promoted_by_id else None),
            "replaced_by": {"id": rep.id, "title": rep.title} if rep else None,
            "created_at": a.created_at, "updated_at": a.updated_at, "archived_at": a.archived_at,
        })
    return out


def _clean_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise AppError(422, "Asset title can't be empty")
    return title


def list_assets(
    db: Session, ctx: Ctx, status: str | None = "approved",
    category: str | None = None, q: str | None = None,
) -> list[dict]:
    stmt = scope.assets_query(ctx.team.id)
    if status and status != "all":
        stmt = stmt.where(Asset.status == status)
    if category:
        stmt = stmt.where(Asset.category == category)
    if q and q.strip():
        needle = f"%{q.strip()}%"
        stmt = stmt.where(or_(Asset.title.ilike(needle), Asset.usage_note.ilike(needle)))
    rows = list(db.scalars(stmt.order_by(Asset.updated_at.desc(), Asset.created_at.desc())))
    return _hydrate(db, ctx.team.id, rows)


def get_asset(db: Session, ctx: Ctx, asset_id: uuid.UUID) -> dict:
    return _hydrate(db, ctx.team.id, [scope.team_asset(db, ctx.team.id, asset_id)])[0]


def create_asset(db: Session, ctx: Ctx, data: AssetCreateIn) -> dict:
    title = _clean_title(data.title)
    if not data.external_url:
        raise AppError(422, "External URL is required")
    scope.require_members(db, ctx.team.id, {data.owner_id})
    asset = Asset(
        team_id=ctx.team.id, title=title, category=data.category, status="approved",
        owner_id=data.owner_id, usage_note=data.usage_note.strip(), external_url=data.external_url,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return _hydrate(db, ctx.team.id, [asset])[0]


def promote_artifact(db: Session, ctx: Ctx, data: AssetPromoteIn) -> dict:
    title = _clean_title(data.title)
    art = scope.team_artifact(db, ctx.team.id, data.artifact_id)
    scope.require_members(db, ctx.team.id, {data.owner_id})
    old = scope.team_asset(db, ctx.team.id, data.replaces_id) if data.replaces_id else None
    asset = Asset(
        team_id=ctx.team.id, title=title, category=data.category, status="approved",
        owner_id=data.owner_id, usage_note=data.usage_note.strip(),
        external_url=data.external_url, artifact_id=art.id, promoted_by_id=ctx.user.id,
    )
    db.add(asset)
    db.flush()
    if old:
        old.status = "archived"
        old.archived_at = datetime.now(timezone.utc)
        old.replaced_by_id = asset.id
    db.commit()
    db.refresh(asset)
    return _hydrate(db, ctx.team.id, [asset])[0]


def update_asset(db: Session, ctx: Ctx, asset_id: uuid.UUID, data: AssetUpdateIn) -> dict:
    asset = scope.team_asset(db, ctx.team.id, asset_id)
    fields = data.model_fields_set
    if "title" in fields and data.title is not None:
        asset.title = _clean_title(data.title)
    if "category" in fields and data.category is not None:
        asset.category = data.category
    if "owner_id" in fields and data.owner_id is not None:
        scope.require_members(db, ctx.team.id, {data.owner_id})
        asset.owner_id = data.owner_id
    if "usage_note" in fields and data.usage_note is not None:
        asset.usage_note = data.usage_note.strip()
    if "external_url" in fields:
        if not data.external_url and not asset.artifact_id:
            raise AppError(422, "An asset without an uploaded file needs an external URL")
        asset.external_url = data.external_url
    if "status" in fields and data.status is not None and data.status != asset.status:
        asset.status = data.status
        asset.archived_at = datetime.now(timezone.utc) if data.status == "archived" else None
    db.commit()
    db.refresh(asset)
    return _hydrate(db, ctx.team.id, [asset])[0]
