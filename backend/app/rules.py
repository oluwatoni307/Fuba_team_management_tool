"""The vocabulary and the status rules. The single owner of both.

Everything else reads from here: database constraints, request checks, the
status service, and the web app (through vocab.generated.ts).
"""

from dataclasses import dataclass
from enum import StrEnum

from .errors import AppError


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Recurrence(StrEnum):
    ONE_TIME = "one_time"
    PERMANENT = "permanent"
    PERIOD = "period"


class CompletionMode(StrEnum):
    REVIEW_REQUIRED = "review_required"
    CONFIRMATION_ONLY = "confirmation_only"


class DeliverableContentType(StrEnum):
    TEXT = "text"
    URL = "url"
    FILE = "file"


class Work(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"


class Approval(StrEnum):
    NOT_APPLICABLE = "not_applicable"
    AWAITING = "awaiting"
    APPROVED = "approved"
    REJECTED = "rejected"


class EventType(StrEnum):
    COMPLETED = "completed"
    APPROVED = "approved"
    REJECTED = "rejected"


class Status(StrEnum):
    """The single word the interface shows for one occurrence."""

    PENDING = "pending"
    AWAITING = "awaiting"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    UPCOMING = "upcoming"  # a task whose first day has not come yet


class Action(StrEnum):
    COMPLETE = "complete"
    APPROVE = "approve"
    REJECT = "reject"


State = tuple[Work, Approval]

# The only legal (work, approval) pairs, each with the word shown for it.
# The database refuses any other pair.
DISPLAY: dict[State, Status] = {
    (Work.PENDING, Approval.NOT_APPLICABLE): Status.PENDING,
    (Work.COMPLETED, Approval.AWAITING): Status.AWAITING,
    (Work.COMPLETED, Approval.APPROVED): Status.APPROVED,
    (Work.COMPLETED, Approval.NOT_APPLICABLE): Status.COMPLETED,
    (Work.PENDING, Approval.REJECTED): Status.REJECTED,
}
VALID_STATES = frozenset(DISPLAY)
NEW_STATE: State = (Work.PENDING, Approval.NOT_APPLICABLE)


@dataclass(frozen=True)
class Transition:
    creator_only: bool
    sources: frozenset[State]
    target: State
    event: EventType


_AWAITING: State = (Work.COMPLETED, Approval.AWAITING)
_CONFIRMED: State = (Work.COMPLETED, Approval.NOT_APPLICABLE)

TRANSITIONS: dict[Action, Transition] = {
    Action.COMPLETE: Transition(
        False,
        frozenset({NEW_STATE, (Work.PENDING, Approval.REJECTED)}),
        _AWAITING,
        EventType.COMPLETED,
    ),
    Action.APPROVE: Transition(
        True, frozenset({_AWAITING}), (Work.COMPLETED, Approval.APPROVED), EventType.APPROVED
    ),
    Action.REJECT: Transition(
        True, frozenset({_AWAITING}), (Work.PENDING, Approval.REJECTED), EventType.REJECTED
    ),
}


def state_of(work: str, approval: str) -> State:
    return (Work(work), Approval(approval))


def display_status(work: str, approval: str) -> Status:
    return DISPLAY[state_of(work, approval)]


def _transition(action: Action, completion_mode: CompletionMode) -> Transition:
    t = TRANSITIONS[action]
    if action is Action.COMPLETE and completion_mode is CompletionMode.CONFIRMATION_ONLY:
        return Transition(t.creator_only, t.sources, _CONFIRMED, t.event)
    return t


def allowed(
    action: Action,
    state: State,
    is_creator: bool,
    completion_mode: CompletionMode = CompletionMode.REVIEW_REQUIRED,
) -> bool:
    t = _transition(action, completion_mode)
    return state in t.sources and (is_creator or not t.creator_only)


def require(
    action: Action,
    state: State,
    is_creator: bool,
    completion_mode: CompletionMode = CompletionMode.REVIEW_REQUIRED,
) -> Transition:
    """Return the transition or raise: 403 for the wrong person, 409 for the wrong state."""
    t = _transition(action, completion_mode)
    if t.creator_only and not is_creator:
        raise AppError(403, "Only the task creator can approve or reject")
    if state not in t.sources:
        raise AppError(409, "That isn't possible in the work's current state")
    return t
