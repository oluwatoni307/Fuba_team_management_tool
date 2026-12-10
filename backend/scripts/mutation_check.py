"""Break the code on purpose and confirm the tests notice.

Each mutation is a small, realistic mistake. The tests must fail for it.
Run from backend/:   python scripts/mutation_check.py
Works on a temporary copy; the real code is never touched.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (what we break, file, original text, broken text)
MUTATIONS = [
    ("anyone can approve or reject (creator check removed)", "app/rules.py",
     "if t.creator_only and not is_creator:", "if False:"),
    ("a reject needs no note", "app/services/occurrences.py",
     "if action is Action.REJECT and not note:", "if False:"),
    ("approved work can be changed again (rejected from any state)", "app/rules.py",
     "return state in t.sources and (is_creator or not t.creator_only)",
     "return is_creator or not t.creator_only"),
    ("tasks of other teams are visible (team filter dropped from the task list)", "app/scope.py",
     "return select(Task).where(Task.team_id == team_id)", "return select(Task)"),
    ("occurrences of other teams are reachable", "app/scope.py",
     ".where(Occurrence.id == occurrence_id, Task.team_id == team_id)",
     ".where(Occurrence.id == occurrence_id)"),
    ("files of other teams are reachable", "app/scope.py",
     ".where(Artifact.id == artifact_id, Task.team_id == team_id)",
     ".where(Artifact.id == artifact_id)"),
    ("the status row is no longer locked (two people can both finish it)", "app/scope.py",
     "stmt = stmt.with_for_update(of=Occurrence)", "pass"),
    ("the scheduler can create the same day twice", "app/services/occurrences.py",
     '.on_conflict_do_nothing(index_elements=["task_id", "scheduled_date"])', ""),
    ("the end date is no longer included", "app/services/recurrence.py",
     "while day <= last:", "while day < last:"),
    ("the request-header guard is switched off", "app/deps.py",
     'if changing and request.headers.get("x-requested-with") != "tt":', "if False:"),
    ("an uploaded file can point at another task's storage", "app/services/artifacts.py",
     'if not data.storage_key.startswith(f"occ/{occ.id}/"):', "if False:"),
    ("the daily job runs without its secret", "app/routes/cron.py",
     'if not secret or not hmac.compare_digest(sent, f"Bearer {secret}"):', "if False:"),
    ("an oversize file is left in storage", "app/services/artifacts.py",
     "get_storage().delete(data.storage_key)", "pass"),
    ("the upload size limit is ignored", "app/services/artifacts.py",
     "if size > limit:", "if False:"),
]


def run_tests(work: Path) -> bool:
    """True when the whole suite passes."""
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"],
                       cwd=work, capture_output=True, text=True)
    return r.returncode == 0


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "backend"
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(
            "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".venv", "node_modules"))
        caught, missed = 0, []
        for what, rel, old, new in MUTATIONS:
            path = work / rel
            original = path.read_text()
            if original.count(old) != 1:
                print(f"SKIP  {what}: expected text not found exactly once in {rel}")
                missed.append(what + " (could not apply)")
                continue
            path.write_text(original.replace(old, new))
            noticed = not run_tests(work)
            path.write_text(original)
            print(("CAUGHT" if noticed else "MISSED"), what, flush=True)
            if noticed:
                caught += 1
            else:
                missed.append(what)
        print(f"\ncaught {caught}/{len(MUTATIONS)}")
        for m in missed:
            print("  not caught:", m)
        return 0 if not missed else 1


if __name__ == "__main__":
    sys.exit(main())
