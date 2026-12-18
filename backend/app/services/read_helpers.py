import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session


def count_by_occurrence(
    db: Session, model: Any, occurrence_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    column = model.occurrence_id
    return dict(
        db.execute(
            select(column, func.count())
            .where(column.in_(occurrence_ids))
            .group_by(column)
        ).all()
    )
