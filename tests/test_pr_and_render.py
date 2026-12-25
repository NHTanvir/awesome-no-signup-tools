from __future__ import annotations

import json
import subprocess
from datetime import date
from pathlib import Path

import pytest
from conftest import SLUG, TOOL, tool, write_entry
from pr_check import check_pr
from pr_check import main as pr_main
from render import item, main, outputs

NEW = tool(name="New", url="https://new.example/")
EMPTY: dict[str, object] = {"checked": None, "entries": {}}


def test_valid_one_file_pr_passes(repo: Path) -> None:
    write_entry(repo, "new", NEW)
    assert check_pr([("A", "entries/new.toml")], repo) == []


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("README.md", "is generated after merge"),
        ("tools.json", "is generated after merge"),
        ("docs/tools-without-signup.md", "is generated after merge"),
        ("data/reviews.toml", "is kept by the maintainer"),
        ("scripts/health.py", "also changed: scripts/health.py"),
    ],
)
def test_pr_touching_other_files_fails(repo: Path, path: str, message: str) -> None:
    write_entry(repo, "new", NEW)
    problems = check_pr([("A", "entries/new.toml"), ("M", path)], repo)
    assert len(problems) == 1 and message in problems[0]


def test_one_entry_per_pr(repo: Path) -> None:
    write_entry(repo, "new", NEW)
    changes = [("A", "entries/new.toml"), ("M", f"entries/{SLUG}.toml")]
    assert check_pr(changes, repo)[0].startswith("one entry per PR")


def test_pr_against_git_base(repo: Path) -> None:
    def git(*args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(["git", *identity, *args], cwd=repo, check=True, capture_output=True)

    git("init", "-b", "develop")
    git("add", "-A")
    git("commit", "-m", "base")
    git("checkout", "-b", "pr")
    write_entry(repo, "new", NEW)
    git("add", "-A")
    git("commit", "-m", "add")
    out = repo / "outputs"
    assert pr_main(["--base", "develop"], repo) == 0
    assert pr_main(["--base", "develop", "--outputs", str(out)], repo) == 0
    assert out.read_text() == "code=false\nentries=entries/new.toml\n"


def test_item() -> None:
    entry = {"slug": SLUG, **TOOL}
    assert item(entry, EMPTY, {SLUG: date(2026, 12, 1)}) == (
        "- [PDF Merge Example](https://tool.example/merge) - Merges PDF files in the browser. "
        "Runs on your device, [open source](https://github.com/example/pdf-merge), "
        "tested 2026-12-01."
    )
    server = {**entry, "client_side": False, "open_source": False, "ads": True}
    health = {"checked": "2026-12-23", "entries": {SLUG: {"state": "login"}}}
    assert item(server, health, {}).endswith(
        "May send input to a server, shows ads, **login**, not tested yet."
    )
    health["entries"] = {SLUG: {"state": "unknown"}}
    assert "unknown" not in item(server, health, {})


def test_outputs(repo: Path) -> None:
    files = outputs(repo)
    assert "**1 tool**, 1 of them run on your device." in files[repo / "README.md"]
    row = json.loads(files[repo / "tools.json"])["tools"][0]
    assert (row["tested"], row["health"], row["ads"]) == ("2026-12-01", "unchecked", False)
    assert "| 2026-12-01 | unchecked |" in files[repo / "docs" / "tools-without-signup.md"]


def test_check_flag(repo: Path) -> None:
    assert main([], repo) == 0 and main(["--check"], repo) == 0
    write_entry(repo, SLUG, tool(blurb="Merges files."))
    assert main(["--check"], repo) == 1
