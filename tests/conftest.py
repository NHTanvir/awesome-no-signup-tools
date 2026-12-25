from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOL: dict[str, object] = {
    "name": "PDF Merge Example",
    "url": "https://tool.example/merge",
    "category": "pdf",
    "blurb": "Merges PDF files in the browser.",
    "client_side": True,
    "open_source": True,
    "repo": "https://github.com/example/pdf-merge",
    "ads": False,
}
SLUG = "pdf-merge-example"


def tool(**overrides: object) -> dict[str, object]:
    return {**TOOL, **overrides}


def write_entry(repo: Path, slug: str, data: dict[str, object]) -> Path:
    path = repo / "entries" / f"{slug}.toml"
    path.write_text("".join(f"{k} = {json.dumps(v)}\n" for k, v in data.items()), encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / "data", tmp_path / "data", ignore=shutil.ignore_patterns("health.json"))
    (tmp_path / "data" / "reviews.toml").write_text(f"{SLUG} = 2026-12-01\n", encoding="utf-8")
    (tmp_path / "entries").mkdir()
    write_entry(tmp_path, SLUG, TOOL)
    return tmp_path
