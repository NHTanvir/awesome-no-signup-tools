"""Open every tool's URL once and write data/health.json.

Usage: python scripts/health.py [--no-write] [--report PATH] [--now YYYY-MM-DD]
       python scripts/health.py entries/a.toml     (only these files, never writes)
Exit codes: 0 nothing to report, 1 something to report.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit

from common import (
    ROOT,
    Json,
    host_of,
    load_entries,
    load_health,
    load_reviews,
    load_words,
    registrable_domain,
)

WORKERS = 24
TIMEOUT_SECONDS = 20
NO_ANSWER = 0
NO_HOST = -1
BROKEN_AFTER = 2
RETEST_AFTER = timedelta(days=90)
USER_AGENT = "Mozilla/5.0 (compatible; awesome-no-signup-tools-check/0.1)"


class Page(NamedTuple):
    status: int
    url: str


Fetch = Callable[[str], Page]


def http_fetch(url: str) -> Page:
    """GET with redirects. NO_HOST when the name does not resolve, NO_ANSWER for other failures."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return Page(response.status, response.url)
    except urllib.error.HTTPError as exc:
        return Page(exc.code, exc.url or url)
    except urllib.error.URLError as exc:
        return Page(NO_HOST if "not known" in str(exc.reason) else NO_ANSWER, url)
    except (TimeoutError, ConnectionError, ValueError):
        return Page(NO_ANSWER, url)


def path_words(url: str) -> set[str]:
    """Whole path segments, and the words inside them: /user/sign-in -> user, sign-in, sign, in."""
    segments = [part for part in urlsplit(url).path.lower().split("/") if part]
    return set(segments) | {word for part in segments for word in re.split(r"[^a-z0-9]+", part)}


def check_page(entry: Json, page: Page, login_words: set[str], root: Path = ROOT) -> Json:
    """ok, moved, login, unknown, or failing (counted; broken after two weeks in a row)."""
    if page.status == NO_HOST:
        return {"state": "failing", "note": "the host name does not resolve"}
    if page.status in (NO_ANSWER, 403, 429):
        return {"state": "unknown", "note": f"no verdict (HTTP {page.status or 'timeout'})"}
    if page.status in (404, 410) or page.status >= 500:
        return {"state": "failing", "note": f"HTTP {page.status}"}
    if page.status != 200:
        return {"state": "unknown", "note": f"no verdict (HTTP {page.status})"}
    home, final = (registrable_domain(host_of(url), root) for url in (entry["url"], page.url))
    if home != final:
        return {"state": "moved", "note": f"now redirects to {host_of(page.url)}"}
    if path_words(page.url) & login_words and not path_words(entry["url"]) & login_words:
        return {"state": "login", "note": f"now redirects to {urlsplit(page.url).path}"}
    return {"state": "ok"}


def with_history(result: Json, previous: Json) -> Json:
    """Two failing weeks in a row make an entry broken; a week without a verdict keeps the count."""
    runs = int(previous.get("bad_runs", 0))
    if result["state"] == "failing":
        state = "broken" if runs + 1 >= BROKEN_AFTER else "failing"
        return {**result, "state": state, "bad_runs": runs + 1}
    return {**result, "bad_runs": runs} if result["state"] == "unknown" and runs else result


def check_all(entries: list[Json], fetch: Fetch, today: date, old: Json, root: Path) -> Json:
    login_words = load_words("login_paths.txt", root)
    with ThreadPoolExecutor(WORKERS) as pool:
        pages = list(pool.map(lambda e: fetch(e["url"]), entries))
    results = {
        entry["slug"]: with_history(
            check_page(entry, page, login_words, root), old["entries"].get(entry["slug"], {})
        )
        for entry, page in zip(entries, pages, strict=True)
    }
    return {"checked": today.isoformat(), "entries": dict(sorted(results.items()))}


def due_for_retest(entries: list[Json], reviews: dict[str, date], today: date) -> list[str]:
    """Never tested, or a tool that sends input to a server and was last tested 90 days ago."""
    due = []
    for entry in entries:
        tested = reviews.get(entry["slug"])
        if tested is None:
            due.append(f"- [ ] test: entries/{entry['slug']}.toml (no test date yet)")
        elif not entry["client_side"] and today - tested > RETEST_AFTER:
            due.append(f"- [ ] test again: entries/{entry['slug']}.toml (last test {tested})")
    return due


def report(health: Json, due: list[str]) -> str:
    lines = [
        f"- {info['state']}: entries/{slug}.toml ({info['note']})"
        for slug, info in health["entries"].items()
        if info["state"] != "ok"
    ]
    if not lines and not due:
        return f"All entries are healthy (checked {health['checked']}).\n"
    out = [f"Tool health, {health['checked']}:", "", *(lines or ["Every URL answered."])]
    return "\n".join([*out, *(["", "Browser tests to do:", "", *due] if due else [])]) + "\n"


def main(argv: list[str], root: Path = ROOT, fetch: Fetch = http_fetch) -> int:
    def option(name: str) -> str | None:
        return argv[argv.index(name) + 1] if name in argv else None

    now = option("--now")
    today = date.fromisoformat(now) if now else datetime.now(UTC).date()
    only = {Path(arg).stem for arg in argv if arg.endswith(".toml")}
    entries = [e for e in load_entries(root) if not only or e["slug"] in only]
    health = check_all(entries, fetch, today, load_health(root), root)
    if "--no-write" not in argv and not only:
        path = root / "data" / "health.json"
        path.write_text(json.dumps(health, indent=2) + "\n", encoding="utf-8")
    text = report(health, [] if only else due_for_retest(entries, load_reviews(root), today))
    print(text, end="")
    target = option("--report")
    if target:
        Path(target).write_text(text, encoding="utf-8")
    states = {info["state"] for info in health["entries"].values()}
    if only:
        return 0 if states <= {"ok", "unknown"} else 1
    return 0 if text.startswith("All entries are healthy") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
