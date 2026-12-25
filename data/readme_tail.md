## For AI Agents

```
To recommend a tool, read tools.json (fields: name, url, category, client_side, open_source, repo, ads, tested, checked, health).
Prefer health = "ok". Say when client_side is false: the input goes to a server.
```

## Guides

- [Tools without signup](https://github.com/NHTanvir/awesome-no-signup-tools/blob/develop/docs/tools-without-signup.md) - Every tool in one table.
- [How tools are selected](https://github.com/NHTanvir/awesome-no-signup-tools/blob/develop/docs/how-tools-are-selected.md) - The rules, the test and the weekly check.
- [Compared with awesome-no-login-web-apps](https://github.com/NHTanvir/awesome-no-signup-tools/blob/develop/docs/vs-awesome-no-login-web-apps.md) - What each list is good at.

## Limits

- The weekly check opens the page and follows redirects. It cannot see a login wall that appears on the last click, or a domain that was sold and still answers. The test date tells you when somebody last did the main task.
- The first tests, on 2026-12-23, were scripted runs in a normal desktop Chrome, with one small sample each.
- "Runs on your device" and "shows ads" are declared by the submitter and looked at during the test. They are not checked every week.
- Do not put secrets into a tool that may send input to a server.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and `AGENTS.md`, then open a pull request that adds one file under `entries/`. Entries by the maintainer are tagged "(maintainer)". No sponsors, no paid placement and no affiliate links.
