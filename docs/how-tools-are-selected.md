# How are tools selected for this list?

## The rules

1. It is free, and its main task works without an account, an email address or a payment.
2. It runs in the browser. Extensions, desktop apps, mobile apps and APIs are out.
3. One entry per registrable domain. On shared hosts such as `github.io`, each account counts as its own domain. A site with many tools gets one entry, for its main page.
4. It does something that no listed tool does, or beats one because it runs on your device, is open source or has no ads.
5. The link is plain: no affiliate, referral or tracking parts.

## The test

The reviewer opens the tool in a private window and does the main task once with a small sample. The result has to appear without a login, an email address or a payment. For a tool that claims to run on your device, the reviewer watches the Network tab: the sample must not be sent. Then the date goes into `data/reviews.toml`.

Tools that may send input to a server are tested again every 90 days, because free limits tend to turn into login walls.

## The weekly check

| State | Meaning |
| --- | --- |
| `ok` | The page answers with 200 on its own domain, and not on a login page |
| `moved` | It redirects to another domain |
| `login` | It redirects to a login or signup page |
| `failing` | No such host, 404, 410 or 5xx this week |
| `broken` | The same, two weeks in a row |
| `unknown` | 403, 429 or a timeout. Never counted as broken |
