"""Comments on one occurrence."""

from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..errors import AppError
from ..models import Comment
from .views import user_out


def add_comment(db: Session, ctx: Ctx, occurrence_id, content: str) -> dict:
    occ, _ = scope.team_occurrence(db, ctx.team.id, occurrence_id)
    text = content.strip()
    if not text:
        raise AppError(422, "Write something first")
    c = Comment(occurrence_id=occ.id, author_id=ctx.user.id, content=text)
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "author": user_out(ctx.user), "content": c.content,
            "created_at": c.created_at}
