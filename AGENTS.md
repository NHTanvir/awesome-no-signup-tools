# Submitting a tool (for AI agents and people)

1. Fork the repo and branch from `develop`.
2. Copy the template below to `entries/<slug>.toml`. The slug is the tool's name in lowercase with hyphens.
3. Fill in every field truthfully. `url` is the page where the tool runs.
4. Run `python scripts/validate.py entries/<slug>.toml` (Python 3.11+, no installs needed).
5. Change no other file. Open a PR to `develop` and fill in the checklist.
6. If CI is red, read its message and push the fix to the same branch.

No fork? Use the "Add a tool" issue form.

## Template

```toml
name = "PDF Merge Example"
url = "https://tool.example/merge"   # the page where the tool runs; https, no query string
category = "pdf"                     # an id from data/categories.toml
blurb = "Merges PDF files in the browser."   # what it does, at most 140 characters
client_side = true                   # the input never leaves the browser
open_source = true
repo = "https://github.com/example/pdf-merge"   # required when open_source = true
ads = false
maintainer = false                   # true only for the maintainer of this list
```

## What CI checks

- One file under `entries/` changed. `README.md`, `tools.json`, `data/health.json` and `docs/tools-without-signup.md` are generated; `data/reviews.toml` belongs to the maintainer.
- Fields and values; the file name matches the name; an https URL without a query string; one entry per registrable domain; no blocked domain.
- The URL answers with 200 on its own domain, and not on a login page. A 403, 429 or timeout is a warning, not a failure.

## Common rejections

- `README.md` or `tools.json` was edited -> remove that change; they are generated.
- The domain is listed already -> edit the existing file in a new PR.
- The URL redirects to a login page or another domain -> link the page where the tool runs.
- The result needs an account, an email address or a payment -> not eligible until there is a free path.
- Affiliate, referral or `utm_` parts, or a shortener -> use the plain address.
- The tool does what a listed tool already does -> name the closest one in the PR and say what is different.
