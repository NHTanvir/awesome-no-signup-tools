"""Shared loading and domain helpers for validate.py, pr_check.py, render.py and health.py."""

from __future__ import annotations

import json
import re
import tomllib
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ("name", "url", "category", "blurb", "client_side", "open_source", "ads")
OPTIONAL = ("repo", "maintainer")
GENERATED = ("README.md", "tools.json", "data/health.json", "docs/tools-without-signup.md")
MAINTAINER_ONLY = ("data/reviews.toml",)
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
Json = dict[str, Any]


def is_generated(path: str) -> bool:
    return path in GENERATED


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower().rstrip(".")


@lru_cache(maxsize=4)
def _suffix_rules(path: Path) -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    """(plain, wildcard, exception) rules of the ICANN and private sections."""
    plain, wild, exceptions = set(), set(), set()
    for line in path.read_text(encoding="utf-8").splitlines():
        rule = line.split()[0] if line.strip() and not line.startswith("//") else ""
        if rule.startswith("!"):
            exceptions.add(rule[1:])
        elif rule.startswith("*."):
            wild.add(rule[2:])
        elif rule:
            plain.add(rule)
    return frozenset(plain), frozenset(wild), frozenset(exceptions)


def registrable_domain(host: str, root: Path = ROOT) -> str:
    """The public suffix plus one label; "" when the host is itself a public suffix."""
    plain, wild, exceptions = _suffix_rules(root / "data" / "public_suffix_list.dat")
    labels = host.lower().rstrip(".").split(".")
    size = 1
    for i in range(len(labels)):
        name, parent = ".".join(labels[i:]), ".".join(labels[i + 1 :])
        if name in exceptions:
            size = len(labels) - i - 1
            break
        if name in plain or parent in wild:
            size = len(labels) - i
            break
    return ".".join(labels[-size - 1 :]) if len(labels) > size else ""


def read_entry(path: Path) -> tuple[Json | None, str | None]:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return None, f"entries/{path.name}: not valid TOML ({exc})"
    except UnicodeDecodeError:
        return None, f"entries/{path.name}: not UTF-8 text"
    return {**data, "slug": path.stem}, None


def load_entries(root: Path = ROOT) -> list[Json]:
    entries = []
    for path in sorted((root / "entries").glob("*.toml")):
        entry, error = read_entry(path)
        if entry is None:
            raise ValueError(error)
        entries.append(entry)
    return entries


def load_categories(root: Path = ROOT) -> list[Json]:
    data = tomllib.loads((root / "data" / "categories.toml").read_text(encoding="utf-8"))
    return list(data["category"])


def load_words(name: str, root: Path = ROOT) -> set[str]:
    """Lines of a text file in data/, without comments."""
    lines = (root / "data" / name).read_text(encoding="utf-8").splitlines()
    return {line.strip().lower() for line in lines if line.strip() and not line.startswith("#")}


def is_blocked(host: str, blocked: set[str]) -> bool:
    return any(host == domain or host.endswith(f".{domain}") for domain in blocked)


def load_reviews(root: Path = ROOT) -> dict[str, date]:
    """Slug -> date of the last test in a clean browser profile."""
    data = tomllib.loads((root / "data" / "reviews.toml").read_text(encoding="utf-8"))
    return {str(slug): value for slug, value in data.items() if isinstance(value, date)}


def load_health(root: Path = ROOT) -> Json:
    path = root / "data" / "health.json"
    if not path.exists():
        return {"checked": None, "entries": {}}
    data: Json = json.loads(path.read_text(encoding="utf-8"))
    return data
