from __future__ import annotations

import json
from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest
from common import load_words
from conftest import SLUG, TOOL, tool, write_entry
from health import NO_ANSWER, NO_HOST, Page, check_page, due_for_retest, main

NOW = ["--now", "2026-12-23"]
ENTRY = {"slug": SLUG, **TOOL}
WORDS = load_words("login_paths.txt")


def gives(status: int, url: str = "") -> Callable[[str], Page]:
    return lambda asked: Page(status, url or asked)


@pytest.mark.parametrize(
    "path", ["/login", "/en/sign-in", "/user/signup?next=/merge", "/auth/start", "/accounts/new"]
)
def test_redirect_to_login_path_marked_login(path: str) -> None:
    page = Page(200, f"https://tool.example{path}")
    assert check_page(ENTRY, page, WORDS)["state"] == "login"


def test_words_that_only_contain_a_login_word_are_fine() -> None:
    for path in ("/author", "/blogin", "/joinery", "/merge"):
        assert check_page(ENTRY, Page(200, f"https://tool.example{path}"), WORDS)["state"] == "ok"


def test_moved_domain_and_subdomain() -> None:
    moved = check_page(ENTRY, Page(200, "https://parked.example/"), WORDS)
    assert moved == {"state": "moved", "note": "now redirects to parked.example"}
    assert check_page(ENTRY, Page(200, "https://app.tool.example/merge"), WORDS)["state"] == "ok"


@pytest.mark.parametrize("status", [403, 429, NO_ANSWER, 401])
def test_403_is_unknown_not_broken(status: int) -> None:
    assert check_page(ENTRY, Page(status, str(ENTRY["url"])), WORDS)["state"] == "unknown"


@pytest.mark.parametrize("status", [404, 410, 500, NO_HOST])
def test_broken_only_after_two_failing_weeks(repo: Path, status: int) -> None:
    def state() -> str:
        saved = json.loads((repo / "data" / "health.json").read_text())["entries"][SLUG]
        return f"{saved['state']} {saved.get('bad_runs', 0)}"

    assert main(NOW, repo, gives(status)) == 1 and state() == "failing 1"
    main(NOW, repo, gives(403))
    assert state() == "unknown 1", "a week without a verdict keeps the count"
    main(NOW, repo, gives(status))
    assert state() == "broken 2"
    assert main(NOW, repo, gives(200)) == 0 and state() == "ok 0"


def test_tools_due_for_a_test() -> None:
    server = {**ENTRY, "client_side": False}
    old, today = {SLUG: date(2026, 9, 1)}, date(2026, 12, 23)
    assert "no test date yet" in due_for_retest([ENTRY], {}, today)[0]
    assert due_for_retest([ENTRY], old, today) == [], "runs on the device"
    assert "test again" in due_for_retest([server], old, today)[0]
    assert due_for_retest([server], {SLUG: date(2026, 12, 1)}, today) == []


def test_pr_mode_checks_one_entry_and_never_writes(repo: Path) -> None:
    write_entry(repo, "new", tool(name="New", url="https://new.example/"))
    assert main(["entries/new.toml"], repo, gives(200)) == 0
    assert main(["entries/new.toml"], repo, gives(403)) == 0, "only a warning"
    assert main(["entries/new.toml"], repo, gives(404)) == 1
    assert main(["entries/new.toml"], repo, gives(200, "https://new.example/login")) == 1
    assert not (repo / "data" / "health.json").exists()
