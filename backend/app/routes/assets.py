import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import Ctx, current_ctx
from ..schemas import AssetCreateIn, AssetPromoteIn, AssetUpdateIn
from ..services import assets

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.get("")
def list_assets(
    status: str = "approved",
    category: str | None = None,
    q: str | None = None,
    ctx: Ctx = Depends(current_ctx),
    db: Session = Depends(get_db),
):
    return assets.list_assets(db, ctx, status=status, category=category, q=q)


@router.post("", status_code=201)
def create_asset(
    body: AssetCreateIn,
    ctx: Ctx = Depends(current_ctx),
    db: Session = Depends(get_db),
):
    return assets.create_asset(db, ctx, body)


@router.post("/promote", status_code=201)
def promote_artifact(
    body: AssetPromoteIn,
    ctx: Ctx = Depends(current_ctx),
    db: Session = Depends(get_db),
):
    return assets.promote_artifact(db, ctx, body)


@router.get("/{asset_id}")
def get_asset(
    asset_id: uuid.UUID,
    ctx: Ctx = Depends(current_ctx),
    db: Session = Depends(get_db),
):
    return assets.get_asset(db, ctx, asset_id)


@router.patch("/{asset_id}")
def update_asset(
    asset_id: uuid.UUID,
    body: AssetUpdateIn,
    ctx: Ctx = Depends(current_ctx),
    db: Session = Depends(get_db),
):
    return assets.update_asset(db, ctx, asset_id, body)
