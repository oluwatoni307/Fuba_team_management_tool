# Architecture

Short on purpose. If something here stops being true, a test should fail. The tests named below are the proof.

## Layers (a layer may only import from layers above it in this list)

| # | Layer | Files | Job |
|---|---|---|---|
| 0 | Vocabulary and numbers | `errors.py`, `rules.py`, `policy.py`, `config.py` | Words, status rules, limits, settings. Imports nothing of ours. |
| 1 | Plumbing | `security.py`, `schemas.py`, `db.py`, `models/`, `storage.py` | Passwords, request shapes, tables, files |
| 2 | Context | `deps.py`, `scope.py` | Who is asking; "only this team's data" |
| 3 | Services | `services/*` | The actual business actions |
| 4 | Routes | `routes/*` | HTTP only: parse, call a service, return |
| 5 | Entry | `main.py`, `cli.py` | Wiring |

Enforced by `tests/test_architecture.py`. Also enforced there: no importing `_private` names across modules, files stay under 150 lines.

## Who owns each fact (change it here, nowhere else)

| Fact | Owner |
|---|---|
| Status words, legal (work, approval) pairs, who may do what | `rules.py` |
| Every number (lengths, days, link lifetimes, page sizes) | `policy.py` |
| "Only this team's data" | `scope.py` (the only file that writes `team_id ==`) |
| Error type | `errors.py` |
| Database shape | `models/` + `migrations/` (must match) |
| Web labels and symbols | `frontend/src/lib/labels.ts` |
| Web copy of backend words and limits | `frontend/src/vocab.generated.ts` (generated; never edited) |
| Colours, sizes, spacing | `frontend/src/styles/tokens.css` |

## If you want to change X, touch these

| Change | Touch |
|---|---|
| Add a priority level | `rules.py`, then `python backend/scripts/export_vocab.py`, add a label in `labels.ts`, add a migration. The build and tests list anything missed. |
| Add a status or action | `rules.py` (table + transitions), label in `labels.ts`, migration for the state constraint. `test_state_rules.py` covers it automatically. |
| Project grouping | `models/project.py`, `models/work.py`, `scope.py`, project service/routes, migration, web project page and task form |
| New task field | `models/work.py`, `schemas.py`, `services/tasks.py`, `views.py`, migration, web `types.ts` and form |
| Task outcomes and completion mode | `models/work.py`, `rules.py`, schemas/services/views, migration, task form and occurrence UI |
| Expected deliverables | `models/deliverables.py`, task deliverable service, occurrence snapshot service, migration, task form and occurrence view |
| Deliverable submissions | `models/deliverables.py`, submission service, occurrence transition and views, migration, submission component |
| Change a limit or lifetime | `policy.py`, re-export vocab |
| Another file store | `storage.py` only. Routes and services use `get_storage()`. One S3 class covers Supabase, R2 and AWS |
| Monthly repeat | `rules.py` (Recurrence), `services/recurrence.py`, migration, `labels.ts` |

## Rules and the check that proves each

| Rule | Check |
|---|---|
| Only the creator approves or rejects; wrong state is 409 | `test_state_rules.py` (every action × every state × creator/other) |
| Database refuses an illegal status pair | `test_state_rules.py`, `test_migrations.py` |
| Nobody sees another team's data, on any route | `test_tenancy.py` (walks every route; an unclassified new route fails) |
| Signed-out requests get 401 | `test_tenancy.py` |
| Two people can't both complete the same work | `test_concurrency.py` |
| Two scheduler runs never double-create a day | `test_concurrency.py` |
| Migrations produce exactly the model schema, and undo cleanly | `test_migrations.py` |
| Layers, ownership, file size, tokens-only CSS | `test_architecture.py` |
| Web words match backend words | `test_architecture.py`, `labels.test.ts` |
| Production refuses the dev secret, cookies secure, database address fixed up | `test_config.py` |
| Daily job needs its secret; catch-up on open works; one team only | `test_cron_and_lazy.py` |
| S3 links are short-lived signed PUT/GET; risky types always download | `test_storage_s3.py` |

**Do the checks actually catch mistakes?** `python backend/scripts/mutation_check.py` breaks the code 14 ways
(drop the creator check, drop a team filter, remove the row lock, make the end date exclusive, switch off the
header guard, and so on) and confirms the tests fail each time. Last run: **caught 14/14**.

## Run all checks

`bash backend/scripts/check.sh` (add `--mutations` for the break-it-on-purpose run).

## Decisions

- **Sync SQLAlchemy, not async.** Team-sized load; simpler to read and test.
- **Day's work is created three ways, all safe to repeat** (unique key + do-nothing insert): a loop in the app (own server), when the dashboard opens (serverless), and a daily cron call (backup).
- **Hosting: Vercel (web app + Python function) + Supabase (database + files).** See `DEPLOY.md`. Files go straight from the browser to storage by signed PUT links; the size limit is checked after upload and oversize files are deleted.
- **Row lock for status changes** (`SELECT … FOR UPDATE`), not optimistic retries. Simple and proven by test.
- **Alembic owns the schema.** The app no longer creates tables on start. Run `alembic upgrade head` first.
- **Signed cookie session, not JWT.** Revocable by changing the secret; no token storage in the browser.
- **Vocabulary generated to the web app**, so one backend change can't leave the UI with stale words.

## Known gaps

- Never run on the real Vercel or Supabase yet: browser upload to Supabase (CORS), download file names, and the pooled database connection are untested there. Link signing is tested offline.
- Free Vercel may be limited to personal, non-commercial use. Check their Terms.
- Files are capped at 25 MB (`MAX_UPLOAD_BYTES`); Supabase free allows 50 MB and 1 GB total.
- No login rate limit, password reset, or email.
- A user belongs to one team.
- No browser test is in the automated suite (the end-to-end run was manual).
