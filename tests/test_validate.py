from __future__ import annotations

from pathlib import Path

import pytest
from common import registrable_domain
from conftest import ROOT, SLUG, TOOL, tool, write_entry
from validate import main, validate

E = f"entries/{SLUG}.toml"


def test_seed_entries_are_valid() -> None:
    assert validate(ROOT) == []


@pytest.mark.parametrize("key", [k for k in TOOL if k != "repo"])
def test_missing_required_field_fails(repo: Path, key: str) -> None:
    write_entry(repo, SLUG, {k: v for k, v in TOOL.items() if k != key})
    assert validate(repo) == [f"{E}: missing required field '{key}'"]


@pytest.mark.parametrize(
    "url", ["https://tool.example/", "https://www.tool.example/x", "https://app.tool.example"]
)
def test_second_entry_on_same_registrable_domain_fails(repo: Path, url: str) -> None:
    write_entry(repo, "split", tool(name="Split", url=url))
    assert validate(repo, {"split"}) == [
        f"entries/split.toml: tool.example already has an entry in {E}; one entry per domain, so "
        "edit that file"
    ]


def test_private_suffix_is_own_domain(repo: Path) -> None:
    write_entry(repo, "a", tool(name="A", url="https://a.github.io/tool/"))
    write_entry(repo, "b", tool(name="B", url="https://b.github.io/tool/"))
    assert validate(repo) == []
    write_entry(repo, "c", tool(name="C", url="https://github.io/"))
    assert "'github.io' is a shared suffix" in validate(repo, {"c"})[0]


@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("shop.example.ck", "shop.example.ck"),
        ("www.ck", "www.ck"),
        ("a.www.ck", "www.ck"),
        ("x.city.kawasaki.jp", "city.kawasaki.jp"),
        ("a.b.c.kawasaki.jp", "b.c.kawasaki.jp"),
        ("carbon.now.sh", "carbon.now.sh"),
    ],
)
def test_wildcard_and_exception_suffix_rules(host: str, expected: str) -> None:
    assert registrable_domain(host) == expected


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"url": "http://tool.example"}, "must be an https URL"),
        ({"url": "https://tool.example/?ref=me"}, "must have no query string"),
        ({"url": "https://bit.ly/x"}, "'bit.ly' is a shortener, directory or store"),
        ({"repo": ""}, "'repo' is required when open_source = true"),
        ({"category": "misc"}, "category must be one of"),
        ({"ads": "no"}, "'ads' must be true or false"),
        ({"stars": 5}, "unknown field(s) stars"),
        ({"blurb": "merges files."}, "capital letter"),
        ({"blurb": "M" * 140 + "."}, "141 characters; the limit is 140"),
        ({"blurb": "The best PDF tool."}, "remove 'best'"),
        ({"blurb": "PDF Merge Example: merges."}, "must not start with the name"),
        ({"name": "Other Name"}, "rename it to entries/other-name.toml"),
    ],
)
def test_field_rules(repo: Path, changes: dict[str, object], message: str) -> None:
    write_entry(repo, SLUG, tool(**changes))
    problems = validate(repo)
    assert len(problems) == 1 and message in problems[0]


def test_main(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([E], repo) == 0
    assert main(["entries/none.toml"], repo) == 1
    (repo / "entries" / "bad.toml").write_text("name = \n", encoding="utf-8")
    assert main(["entries/bad.toml"], repo) == 1
    assert "not valid TOML" in capsys.readouterr().out
