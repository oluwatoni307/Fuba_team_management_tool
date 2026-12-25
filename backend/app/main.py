import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import IntegrityError

from .config import get_settings
from .db import SessionLocal
from .deps import require_xhr
from .errors import AppError
from .routes import assets, auth, cron, files, projects, tasks
from .security import COOKIE, read_session
from .services.occurrences import run_scheduler

log = logging.getLogger("scheduler")


def _scheduler_once() -> None:
    with SessionLocal() as db:
        n = run_scheduler(db)
        if n:
            log.info("created %s occurrences", n)


async def _scheduler_loop(interval: int) -> None:
    while True:
        try:
            await asyncio.to_thread(_scheduler_once)
        except Exception:  # keep the loop alive
            log.exception("scheduler run failed")
        await asyncio.sleep(interval)


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    job = asyncio.create_task(_scheduler_loop(s.scheduler_interval)) if s.scheduler_enabled else None
    yield
    if job:
        job.cancel()


app = FastAPI(title="Team Tasks", lifespan=lifespan)
guard = [Depends(require_xhr)]
app.include_router(auth.router, dependencies=guard)
app.include_router(tasks.router, dependencies=guard)
app.include_router(projects.router, dependencies=guard)
app.include_router(assets.router, dependencies=guard)
app.include_router(cron.router)  # guarded by CRON_SECRET, not by a login
app.include_router(files.router)  # its own routes opt in to the guard; signed links carry their own proof


@app.exception_handler(AppError)
async def app_error(_: Request, exc: AppError):
    return JSONResponse({"detail": exc.message}, status_code=exc.status)


@app.exception_handler(IntegrityError)
async def integrity_error(_: Request, exc: IntegrityError):
    return JSONResponse({"detail": "That conflicts with existing data"}, status_code=409)


@app.get("/api/health")
def health():
    return {"ok": True}


_dist = Path(get_settings().frontend_dir)
_index = _dist / "index.html"
if _dist.is_dir():
    # Serves the built web app; any other page address falls back to index.html.
    app.frontend("/", directory=_dist, fallback="index.html")


@app.get("/{path:path}", include_in_schema=False)
def spa_fallback(path: str, request: Request):
    if "{" in path:
        if not read_session(request.cookies.get(COOKIE)):
            raise AppError(401, "Please sign in")
        raise AppError(404, "Not Found")
    if path == "api" or path.startswith("api/"):
        if not read_session(request.cookies.get(COOKIE)):
            raise AppError(401, "Please sign in")
        raise AppError(404, "Not Found")
    if path and _dist.is_dir():
        dist_root = _dist.resolve()
        candidate = (dist_root / path).resolve()
        if candidate.is_relative_to(dist_root) and candidate.is_file():
            return FileResponse(candidate)
    if not _index.is_file():
        raise AppError(404, "Not Found")
    return FileResponse(_index)
