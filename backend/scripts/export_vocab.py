"""Write the web app's copy of the shared vocabulary.

rules.py and policy.py own these words and numbers. The web app must not
retype them, so this script writes frontend/src/vocab.generated.ts.
A test fails whenever the file is out of date.

    python scripts/export_vocab.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import policy  # noqa: E402
from app.rules import CompletionMode, DeliverableContentType, Priority, Recurrence, Status  # noqa: E402

TARGET = ROOT.parent / "frontend" / "src" / "vocab.generated.ts"


def _words(name: str, vocabulary: type) -> str:
    items = ", ".join(f"'{v.value}'" for v in vocabulary)  # type: ignore[attr-defined]
    return f"export const {name} = [{items}] as const\n"


def render() -> str:
    limits = {
        "taskName": policy.TASK_NAME_MAX,
        "projectName": policy.PROJECT_NAME_MAX,
        "completionCriteria": policy.COMPLETION_CRITERIA_MAX,
        "measurementUnit": policy.MEASUREMENT_UNIT_MAX,
        "deliverableTitle": policy.DELIVERABLE_TITLE_MAX,
        "deliverableUrl": policy.DELIVERABLE_URL_MAX,
        "description": policy.DESCRIPTION_MAX,
        "comment": policy.COMMENT_MAX,
        "rejectNote": policy.REJECT_NOTE_MAX,
        "userName": policy.USER_NAME_MAX,
        "passwordMin": policy.MIN_PASSWORD,
        "historyPage": policy.HISTORY_PAGE,
    }
    lines = [
        "// Generated from backend/app/rules.py and policy.py. Do not edit by hand.",
        "// Run: python backend/scripts/export_vocab.py",
        _words("PRIORITIES", Priority).rstrip(),
        _words("RECURRENCES", Recurrence).rstrip(),
        _words("STATUSES", Status).rstrip(),
        _words("COMPLETION_MODES", CompletionMode).rstrip(),
        _words("DELIVERABLE_CONTENT_TYPES", DeliverableContentType).rstrip(),
        "export const LIMITS = {",
        *[f"  {k}: {v}," for k, v in limits.items()],
        "} as const",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    TARGET.write_text(render())
    print(f"wrote {TARGET}")
