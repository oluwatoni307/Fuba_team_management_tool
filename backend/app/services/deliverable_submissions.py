"""Current submissions for occurrence-level expected deliverables."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import scope
from ..deps import Ctx
from ..errors import AppError
from ..models import DeliverableSubmission, OccurrenceDeliverable
from ..rules import Work
from ..schemas import DeliverableSubmissionIn


def save_submission(
    db: Session,
    ctx: Ctx,
    occurrence_id: uuid.UUID,
    deliverable_id: uuid.UUID,
    data: DeliverableSubmissionIn,
) -> DeliverableSubmission:
    occurrence, _ = scope.team_occurrence(db, ctx.team.id, occurrence_id, lock=True)
    if occurrence.work_status != Work.PENDING.value:
        raise AppError(409, "Submissions can only be changed before completion or after rejection")
    deliverable = db.scalar(
        select(OccurrenceDeliverable).where(
            OccurrenceDeliverable.id == deliverable_id,
            OccurrenceDeliverable.occurrence_id == occurrence.id,
        )
    )
    if deliverable is None:
        raise AppError(404, "Not found")

    text_content = data.text_content.strip() if data.text_content is not None else None
    url = str(data.url) if data.url is not None else None
    artifact_id = data.artifact_id
    if deliverable.content_type == "text":
        if not text_content:
            raise AppError(422, "Enter text for this deliverable")
        url, artifact_id = None, None
    elif deliverable.content_type == "url":
        if not url:
            raise AppError(422, "Enter a valid URL for this deliverable")
        text_content, artifact_id = None, None
    else:
        if artifact_id is None:
            raise AppError(422, "Choose an uploaded file for this deliverable")
        artifact = scope.team_artifact(db, ctx.team.id, artifact_id)
        if artifact.occurrence_id != occurrence.id:
            raise AppError(422, "The file must be attached to this occurrence")
        text_content, url = None, None

    submission = db.scalar(
        select(DeliverableSubmission)
        .where(DeliverableSubmission.occurrence_deliverable_id == deliverable.id)
        .with_for_update()
    )
    if submission is None:
        submission = DeliverableSubmission(
            occurrence_id=occurrence.id,
            occurrence_deliverable_id=deliverable.id,
            submitted_by=ctx.user.id,
        )
        db.add(submission)
    submission.text_content = text_content
    submission.url = url
    submission.artifact_id = artifact_id
    submission.submitted_by = ctx.user.id
    db.flush()
    db.commit()
    return submission


def required_missing(db: Session, occurrence_id: uuid.UUID) -> list[OccurrenceDeliverable]:
    existing_submission = (
        select(DeliverableSubmission.id)
        .where(DeliverableSubmission.occurrence_deliverable_id == OccurrenceDeliverable.id)
        .exists()
    )
    return list(
        db.scalars(
            select(OccurrenceDeliverable)
            .where(
                OccurrenceDeliverable.occurrence_id == occurrence_id,
                OccurrenceDeliverable.is_required.is_(True),
                ~existing_submission,
            )
            .order_by(OccurrenceDeliverable.position, OccurrenceDeliverable.id)
        )
    )
