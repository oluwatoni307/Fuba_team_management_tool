# Team Tasks

A small team workspace for tasks, optional project groupings, repeating work, files, comments, and approval.
Built from `team-tasks-build-brief.md`. Backend: FastAPI + PostgreSQL. Web app: React + TypeScript.

## Run it (development)

1. **Database.** Create a PostgreSQL database, then set `DATABASE_URL`, for example
   `postgresql+psycopg://user:pass@localhost/teamtasks`.
2. **Backend.**
   ```
   cd backend
   pip install -r requirements.txt
   alembic upgrade head                      # builds the tables
   python -m app.cli create-team --team-name "My team" --name "Your Name" --email you@example.com
   uvicorn app.main:app --port 8000
   ```
   `create-team` makes the team and its first member (the team creator). Alembic owns the database shape; the app does not create tables itself.
3. **Web app.**
   ```
   cd frontend
   npm install
   npm run dev        # http://localhost:5173, sends /api to port 8000
   ```
   For one-process use: `npm run build`, and the backend serves `frontend/dist` itself.
4. Sign in, open **Profile**, and create invite links for teammates.

## Settings (environment variables)

| Name | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | local dev database | PostgreSQL connection |
| `SECRET_KEY` | dev value | **Set this in production** (`APP_ENV=production` refuses the dev value) |
| `COOKIE_SECURE` | `0` (`1` in production) | Cookie only sent over HTTPS |
| `STORAGE_BACKEND` | `local` | `local` (disk) or `s3` (Supabase, R2, AWS) |
| `STORAGE_DIR` | `./storage` | Where local files go |
| `S3_BUCKET`, `S3_ENDPOINT`, `S3_REGION` | empty, empty, `us-east-1` | For `s3`; credentials come from `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` |
| `MAX_UPLOAD_BYTES` | 25 MB | Upload limit |
| `CRON_SECRET` | empty | Lets the host's daily job call `/api/cron/daily` |
| `LAZY_SCHEDULE` | `0` (`1` on Vercel) | Create today's work when the dashboard opens |
| `SCHEDULER_ENABLED`, `SCHEDULER_INTERVAL` | `1`, `600` | New occurrences are created every 10 minutes |

## Deploy

Free Vercel + Supabase: see `DEPLOY.md`.

## Checks

```
bash backend/scripts/check.sh               # lint, types, all tests (backend + web)
bash backend/scripts/check.sh --mutations   # also breaks the code on purpose to prove the tests notice
```
Needs a PostgreSQL test database. See `ARCHITECTURE.md` for the layers, who owns each fact, and which test proves each rule.
After changing `rules.py` or `policy.py`, run `python backend/scripts/export_vocab.py`.

## Decisions made while building

- Login uses a signed, HTTP-only cookie. Changing requests must send `X-Requested-With: tt`.
- Everyone sees times in the **team timezone**.
- A user belongs to one team in this release.
- Schedule edits only reach today and later. An end date can't be in the past.
- A one-time task's date can change only while its work is untouched.
- New tasks require creator review by default; confirmation-only completion is optional.
- Completion criteria and numeric measurements are optional; measurements use fixed precision.
- Deliverable definitions are archived when removed; each new occurrence snapshots its active expectations.
- Existing occurrences are not backfilled when deliverables are first defined.
- Each required deliverable needs one current submission before completion; later submissions replace the current value.
- Rejecting clears "completed by" and adds the feedback as a comment. The history keeps every step.
- Uploaded files are always downloaded, never shown inline, except plain images and mp4/webm video.

## Not done yet

- Not yet run on real Vercel or Supabase (see `DEPLOY.md`, "If something fails").
- No login rate limit, password reset, or email sending.
