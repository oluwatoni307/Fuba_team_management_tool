"""Business policy numbers. To change a limit, change it here only.

Deployment settings (database, secrets, storage) live in config.py instead.
The web app receives the text limits through vocab.generated.ts.
"""

# People and sign-in
INVITE_DAYS = 7
MIN_PASSWORD = 10
SESSION_DAYS = 14
USER_NAME_MAX = 80

# Text limits
TASK_NAME_MAX = 120
PROJECT_NAME_MAX = 120
DESCRIPTION_MAX = 4000
COMPLETION_CRITERIA_MAX = 4000
MEASUREMENT_UNIT_MAX = 120
DELIVERABLE_TITLE_MAX = 160
DELIVERABLE_URL_MAX = 2048
COMMENT_MAX = 4000
REJECT_NOTE_MAX = 2000
FILE_NAME_MAX = 255

# Files
UPLOAD_LINK_SECONDS = 15 * 60
DOWNLOAD_LINK_SECONDS = 5 * 60
INLINE_FILE_TYPES = frozenset({
    "image/png", "image/jpeg", "image/gif", "image/webp", "video/mp4", "video/webm",
})

# Lists
HISTORY_PAGE = 30
HISTORY_PAGE_MAX = 100
