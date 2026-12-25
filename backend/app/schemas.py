import uuid
from datetime import date
from decimal import Decimal

from typing import Literal

from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator, model_validator

from .policy import (
    COMMENT_MAX,
    COMPLETION_CRITERIA_MAX,
    DELIVERABLE_TITLE_MAX,
    DELIVERABLE_URL_MAX,
    DESCRIPTION_MAX,
    FILE_NAME_MAX,
    MEASUREMENT_UNIT_MAX,
    PROJECT_NAME_MAX,
    REJECT_NOTE_MAX,
    TASK_NAME_MAX,
    USER_NAME_MAX,
)
from .rules import CompletionMode, DeliverableContentType, Priority, Recurrence


class LoginIn(BaseModel):
    email: str
    password: str


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=USER_NAME_MAX)


class InviteIn(BaseModel):
    email: EmailStr


class AcceptIn(BaseModel):
    token: str
    name: str = Field(min_length=1, max_length=USER_NAME_MAX)
    password: str


class TaskDeliverableIn(BaseModel):
    id: uuid.UUID | None = None
    title: str = Field(min_length=1, max_length=DELIVERABLE_TITLE_MAX)
    description: str = Field(default="", max_length=DESCRIPTION_MAX)
    content_type: DeliverableContentType
    is_required: bool = True


class DeliverableSubmissionIn(BaseModel):
    text_content: str | None = Field(default=None, max_length=DESCRIPTION_MAX)
    url: HttpUrl | None = None
    artifact_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def require_one_content_value(self) -> "DeliverableSubmissionIn":
        supplied = sum(value is not None for value in (self.text_content, self.url, self.artifact_id))
        if supplied != 1:
            raise ValueError("Provide exactly one text, URL, or file submission")
        if self.url is not None and len(str(self.url)) > DELIVERABLE_URL_MAX:
            raise ValueError("URL is too long")
        return self


class TaskIn(BaseModel):
    name: str = Field(min_length=1, max_length=TASK_NAME_MAX)
    description: str = Field(default="", max_length=DESCRIPTION_MAX)
    priority: Priority
    responsible_id: uuid.UUID
    participant_ids: list[uuid.UUID] = []
    recurrence_type: Recurrence
    start_date: date
    end_date: date | None = None
    weekdays: list[int] = []
    project_id: uuid.UUID | None = None
    completion_criteria: str | None = Field(default=None, max_length=COMPLETION_CRITERIA_MAX)
    completion_mode: CompletionMode = CompletionMode.REVIEW_REQUIRED
    baseline: Decimal | None = Field(default=None, max_digits=14, decimal_places=2)
    target: Decimal | None = Field(default=None, max_digits=14, decimal_places=2)
    measurement_unit: str | None = Field(default=None, max_length=MEASUREMENT_UNIT_MAX)
    deliverables: list[TaskDeliverableIn] = Field(default_factory=list)


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=PROJECT_NAME_MAX)
    description: str = Field(default="", max_length=DESCRIPTION_MAX)


class RejectIn(BaseModel):
    note: str = Field(min_length=1, max_length=REJECT_NOTE_MAX)


class CommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=COMMENT_MAX)


class UploadRequest(BaseModel):
    file_name: str = Field(min_length=1, max_length=FILE_NAME_MAX)
    size: int = Field(gt=0)


class ArtifactIn(BaseModel):
    storage_key: str
    file_name: str = Field(min_length=1, max_length=FILE_NAME_MAX)
    file_type: str = Field(default="application/octet-stream", max_length=120)


AssetCategory = Literal["brand", "template", "sop", "media", "output", "other"]
AssetStatus = Literal["approved", "archived"]


def _check_http_url(v: str | None) -> str | None:
    s = v.strip() if v is not None else ""
    if not s:
        return None
    if len(s) > 1000 or not s.lower().startswith(("https://", "http://")):
        raise ValueError("URL must start with https:// or http:// (max 1000 chars)")
    return s


class AssetCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    category: AssetCategory
    owner_id: uuid.UUID
    usage_note: str = Field(default="", max_length=280)
    external_url: str
    _url = field_validator("external_url")(_check_http_url)


class AssetPromoteIn(AssetCreateIn):
    artifact_id: uuid.UUID
    external_url: str | None = None
    replaces_id: uuid.UUID | None = None


class AssetUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    category: AssetCategory | None = None
    owner_id: uuid.UUID | None = None
    usage_note: str | None = Field(default=None, max_length=280)
    external_url: str | None = None
    status: AssetStatus | None = None
    _url = field_validator("external_url")(_check_http_url)
