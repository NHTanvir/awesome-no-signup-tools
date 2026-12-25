"""Validate entries/*.toml without network access. Exit 1 and print each problem if any fail.

Usage: python scripts/validate.py                    (every entry)
       python scripts/validate.py entries/a.toml     (only these files, duplicates against all)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from common import (
    OPTIONAL,
    REQUIRED,
    ROOT,
    SLUG,
    Json,
    host_of,
    is_blocked,
    load_categories,
    load_words,
    read_entry,
    registrable_domain,
    slugify,
)

MAX_BLURB = 140
BOOLEANS = ("client_side", "open_source", "ads", "maintainer")
SALES_WORDS = re.compile(
    r"#\s?1\b|\b(best|ultimate|leading|world[- ]class|revolutionary|game[- ]chang\w+|"
    r"cutting[- ]edge|blazing\w*|must[- ]have|unrivall?ed)\b",
    re.IGNORECASE,
)


def _check_types(label: str, fields: Json) -> list[str]:
    problems = []
    for key, value in fields.items():
        if key in BOOLEANS and not isinstance(value, bool):
            problems.append(f"{label}: '{key}' must be true or false")
        elif key not in BOOLEANS and not isinstance(value, str):
            problems.append(f"{label}: '{key}' must be a string")
        elif key not in (*BOOLEANS, "repo") and not value.strip():
            problems.append(f"{label}: '{key}' must not be empty")
    return problems


def _check_url(label: str, url: str, blocked: set[str], root: Path) -> list[str]:
    host = host_of(url)
    if not url.startswith("https://") or "." not in host or " " in url:
        return [f"{label}: 'url' must be an https URL"]
    if "?" in url:
        return [f"{label}: 'url' must have no query string; remove tracking or referral parts"]
    if is_blocked(host, blocked):
        return [f"{label}: '{host}' is a shortener, directory or store; link the tool itself"]
    if not registrable_domain(host, root):
        return [f"{label}: '{host}' is a shared suffix, not a site"]
    return []


def _check_repo(label: str, fields: Json) -> list[str]:
    repo = fields.get("repo", "")
    if fields["open_source"] and not repo:
        return [f"{label}: 'repo' is required when open_source = true"]
    if repo and not repo.startswith("https://"):
        return [f"{label}: 'repo' must be an https URL"]
    return []


def _check_blurb(label: str, blurb: str, name: str) -> list[str]:
    problems = []
    if re.match(rf"{re.escape(name)}(?=[\s.,!?:-])", blurb, re.IGNORECASE):
        problems.append(f"{label}: blurb must not start with the name '{name}'")
    if not re.match(r"^[A-Z0-9]", blurb) or not blurb.endswith("."):
        problems.append(f"{label}: blurb must start with a capital letter and end with a period")
    if len(blurb) > MAX_BLURB:
        problems.append(f"{label}: blurb is {len(blurb)} characters; the limit is {MAX_BLURB}")
    if "://" in blurb or "](" in blurb or "`" in blurb:
        problems.append(f"{label}: blurb must be plain text without links or code")
    sales = SALES_WORDS.search(blurb)
    if sales:
        problems.append(f"{label}: blurb must say what it does; remove '{sales.group(0)}'")
    return problems


def check_entry(entry: Json, categories: set[str], blocked: set[str], root: Path) -> list[str]:
    label = f"entries/{entry['slug']}.toml"
    fields = {k: v for k, v in entry.items() if k != "slug"}
    problems = [f"{label}: missing required field '{key}'" for key in REQUIRED if key not in fields]
    unknown = set(fields) - set(REQUIRED) - set(OPTIONAL)
    if unknown:
        problems.append(f"{label}: unknown field(s) {', '.join(sorted(unknown))}")
    problems = problems or _check_types(label, fields)
    if problems:
        return problems
    if not SLUG.fullmatch(entry["slug"]) or entry["slug"] != slugify(fields["name"]):
        problems.append(
            f"{label}: file name must match the name; rename it to "
            f"entries/{slugify(fields['name'])}.toml"
        )
    if fields["category"] not in categories:
        problems.append(f"{label}: category must be one of {', '.join(sorted(categories))}")
    problems += _check_url(label, fields["url"], blocked, root)
    problems += _check_repo(label, fields)
    return problems + _check_blurb(label, fields["blurb"], fields["name"])


def validate(root: Path = ROOT, only: set[str] | None = None) -> list[str]:
    """Check every entry, or only the slugs in `only` (duplicates are checked against all)."""
    categories = {str(c["id"]) for c in load_categories(root)}
    blocked = load_words("blocked_domains.txt", root)
    problems: list[str] = []
    seen: dict[str, str] = {}
    for path in sorted((root / "entries").glob("*.toml")):
        selected = only is None or path.stem in only
        entry, error = read_entry(path)
        if entry is None:
            problems += [str(error)] if selected else []
            continue
        if selected:
            problems += check_entry(entry, categories, blocked, root)
        domain = registrable_domain(host_of(str(entry.get("url", ""))), root)
        if not domain:
            continue
        other = seen.setdefault(domain, path.stem)
        if other != path.stem and (selected or other in (only or ())):
            new, old = (path.stem, other) if selected else (other, path.stem)
            problems.append(
                f"entries/{new}.toml: {domain} already has an entry in entries/{old}.toml; one "
                "entry per domain, so edit that file"
            )
    return problems


def main(argv: list[str], root: Path = ROOT) -> int:
    missing = [arg for arg in argv if not (root / "entries" / f"{Path(arg).stem}.toml").exists()]
    if missing:
        print("\n".join(f"{arg}: file not found" for arg in missing))
        return 1
    only = {Path(arg).stem for arg in argv} if argv else None
    problems = validate(root, only)
    for problem in problems:
        print(problem)
    checked = len(only) if only is not None else len(list((root / "entries").glob("*.toml")))
    print(f"{checked} entries checked, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
