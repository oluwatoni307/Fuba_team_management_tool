"""Entry point for Vercel: it looks for `app` in this file. All real code is in backend/app."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app.main import app  # noqa: E402,F401
