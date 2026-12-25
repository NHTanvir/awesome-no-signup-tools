# Contributing

The steps and the template are in [AGENTS.md](AGENTS.md). The selection rules and the test are in [docs/how-tools-are-selected.md](docs/how-tools-are-selected.md).

## Review

- A correct one-file PR passes `pr.yml`. The review target is 48 hours. We test at most 20 tools a day, so a long queue can take longer; an untested entry is never merged.
- After the test, the maintainer adds the date to `data/reviews.toml` and merges with a merge commit, never squashed.
- After the merge, `render.yml` rebuilds the generated files.
- A weekly job opens every URL and updates one "Tool health" issue. It also lists the tools that are due for a new test.
- One open PR per account. A red PR is closed after 7 days without a fix. A domain that is closed twice for the same rule goes into `data/blocked_domains.txt`.

## Maintainer setup (once)

```sh
gh api -X PUT repos/NHTanvir/awesome-no-signup-tools/actions/permissions/fork-pr-contributor-approval \
  -f approval_policy=first_time_contributors_new_to_github
gh repo edit NHTanvir/awesome-no-signup-tools --add-topic awesome,awesome-list,no-signup,no-login,no-signup-tools,no-login-web-apps,online-tools,free-online-tools \
  --add-topic web-tools,browser-tools,web-apps,client-side,privacy,free-tools \
  --description "awesome-no-signup-tools is a curated list of free browser tools that work without an account: no signup, no login, no paywall, links checked weekly"
```

The first command lets `pr.yml` run on most first-time contributors' PRs without a click. The second is needed because awesome-lint fails without a description and the topics `awesome` and `awesome-list`. Merge only when `pr.yml` is green. Do not make it a required check, because `render.yml` pushes the generated files straight to `develop`.

## Development

```sh
uv sync
uv run ruff check . && uv run mypy && uv run pytest
uv run python scripts/validate.py
uv run python scripts/health.py
uv run python scripts/render.py
```

`data/public_suffix_list.dat` is a copy of the [Public Suffix List](https://publicsuffix.org) (Mozilla Public License 2.0, version 2026-12-22). Everything else in this repo is CC0-1.0.
