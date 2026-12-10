import uuid
from datetime import date

from pydantic import BaseModel, EmailStr, Field

from .policy import COMMENT_MAX, DESCRIPTION_MAX, FILE_NAME_MAX, REJECT_NOTE_MAX, TASK_NAME_MAX, USER_NAME_MAX
from .rules import Priority, Recurrence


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
