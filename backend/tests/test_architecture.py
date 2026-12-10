"""Architecture rules, written as checks. Each one names the risk it guards."""

import ast
import re
from pathlib import Path

import export_vocab
import pytest

BACKEND = Path(__file__).resolve().parent.parent
APP = BACKEND / "app"
WEB = BACKEND.parent / "frontend" / "src"

# Lower layers know nothing about higher ones. Risk: a change in one place
# silently depends on, or breaks, code that should be unrelated.
LAYER = {
    "errors": 0, "rules": 0, "policy": 0, "config": 0,
    "security": 1, "schemas": 1, "db": 1, "models": 1, "storage": 1,
    "deps": 2, "scope": 2,
    "services": 3,
    "routes": 4,
    "main": 5, "cli": 5,
}


def _py_files() -> list[Path]:
    return sorted(p for p in APP.rglob("*.py") if "__pycache__" not in p.parts)


def _imports(path: Path) -> list[tuple[str, str]]:
    """(top-level app module, imported name) for every import of our own code."""
    pkg = ["app", *path.relative_to(APP).parts[:-1]]
    found = []
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom) and node.level:
            base = pkg[: len(pkg) - (node.level - 1)]
            mod = [*base, *(node.module.split(".") if node.module else [])]
            if mod == ["app"]:
                found += [(a.name, a.name) for a in node.names]
            else:
                found += [(mod[1], a.name) for a in node.names]
    return found


def _top(path: Path) -> str:
    return path.relative_to(APP).parts[0].removesuffix(".py")


@pytest.mark.parametrize("path", _py_files(), ids=lambda p: str(p.relative_to(APP)))
def test_imports_only_point_downwards(path):
    if path.name == "__init__.py" and path.parent == APP:
        return
    me = _top(path)
    for target, name in _imports(path):
        assert me in LAYER and target in LAYER, f"{path.name}: classify {me}/{target} in LAYER"
        assert LAYER[me] >= LAYER[target], f"{path.name} (layer {LAYER[me]}) imports {target} (layer {LAYER[target]})"
        assert not name.startswith("_"), f"{path.name} imports private name {name}"


def test_team_boundary_is_written_in_one_place():
    """Risk: one forgotten team filter leaks another team's data."""
    pattern = re.compile(r"\.team_id\s*==")
    offenders = [p.name for p in _py_files() if p.name != "scope.py" and pattern.search(p.read_text())]
    assert offenders == [], f"team filters outside scope.py: {offenders}"


def _code_files() -> list[Path]:
    web = [p for p in WEB.rglob("*") if p.suffix in {".ts", ".tsx", ".css"} and p.name != "vocab.generated.ts"]
    return _py_files() + sorted((BACKEND / "tests").glob("*.py")) + sorted(web)


@pytest.mark.parametrize("path", _code_files(), ids=lambda p: p.name)
def test_files_stay_small(path):
    """Risk: big files hide mixed responsibilities and are hard for people and agents to hold in mind."""
    assert len(path.read_text().splitlines()) <= 150


HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
PIXELS = re.compile(r"(?<![\w-])\d*\.?\d+px\b")


def test_styles_use_tokens_only():
    """Risk: hardcoded colors and sizes drift from the approved design."""
    bad = []
    for path in sorted((WEB / "styles").glob("*.css")):
        if path.name == "tokens.css":
            continue
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if "@media" in line:
                continue  # media queries cannot read variables
            body = re.sub(r"var\([^)]*\)", "", line)
            if HEX.search(body) or PIXELS.search(body) or re.search(r"rgb\(|hsl\(", body):
                bad.append(f"{path.name}:{n}: {line.strip()}")
    assert bad == [], "\n".join(bad)


def test_components_have_no_hardcoded_colors_or_sizes():
    bad = []
    for path in sorted(WEB.rglob("*.tsx")):
        for n, line in enumerate(path.read_text().splitlines(), 1):
            body = re.sub(r"var\([^)]*\)", "", line)
            if HEX.search(body) or PIXELS.search(body):
                bad.append(f"{path.name}:{n}: {line.strip()}")
    assert bad == [], "\n".join(bad)


def test_web_vocabulary_matches_the_backend():
    """Risk: the web app shows or sends words the backend no longer knows."""
    current = (WEB / "vocab.generated.ts").read_text()
    assert current == export_vocab.render(), "run: python backend/scripts/export_vocab.py"
