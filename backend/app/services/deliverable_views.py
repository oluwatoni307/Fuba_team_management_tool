import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Artifact, DeliverableSubmission, OccurrenceDeliverable, User

Row = dict[str, Any]


def occurrence_deliverables_out(
    db: Session,
    occurrence_id: uuid.UUID,
    people: dict[uuid.UUID, User],
) -> list[Row]:
    definitions = list(db.scalars(
        select(OccurrenceDeliverable)
        .where(OccurrenceDeliverable.occurrence_id == occurrence_id)
        .order_by(OccurrenceDeliverable.position, OccurrenceDeliverable.id)
    ))
    if not definitions:
        return []
    submissions = db.execute(
        select(DeliverableSubmission, Artifact)
        .outerjoin(Artifact, Artifact.id == DeliverableSubmission.artifact_id)
        .where(DeliverableSubmission.occurrence_deliverable_id.in_([d.id for d in definitions]))
    ).all()
    by_deliverable = {submission.occurrence_deliverable_id: (submission, artifact)
                      for submission, artifact in submissions}
    return [
        {
            "id": item.id,
            "source_deliverable_id": item.source_deliverable_id,
            "title": item.title,
            "description": item.description,
            "content_type": item.content_type,
            "is_required": item.is_required,
            "position": item.position,
            "submission": _submission_out(by_deliverable.get(item.id), people),
        }
        for item in definitions
    ]


def _submission_out(
    row: tuple[DeliverableSubmission, Artifact | None] | None,
    people: dict[uuid.UUID, User],
) -> Row | None:
    if row is None:
        return None
    submission, artifact = row
    submitter = people.get(submission.submitted_by)
    return {
        "id": submission.id,
        "text_content": submission.text_content,
        "url": submission.url,
        "artifact": (
            {
                "id": artifact.id,
                "file_name": artifact.file_name,
                "file_type": artifact.file_type,
                "size": artifact.size,
            }
            if artifact else None
        ),
        "submitted_by": (
            {"id": submitter.id, "name": submitter.name, "email": submitter.email}
            if submitter else None
        ),
        "created_at": submission.created_at,
        "updated_at": submission.updated_at,
    }
