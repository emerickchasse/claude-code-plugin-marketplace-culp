# Contributing

One of the plugins catalogued here is developed in this repository and one is
not, so where a change belongs depends on which plugin it touches.

## What a pull request here can change

| Change | Where | Accepted |
| --- | --- | --- |
| The free plugin: a skill, a script, a reference | `claude-usage-limits-optimizer/` | **yes** — it is MIT and this is where it lives |
| `claude-usage-limits` (the paid plugin) | not here: its repository is private | no, open an issue |
| A typo or an error in the documentation | not here: the copy under `docs/` is generated from the site source | file an issue naming the page and the sentence |
| The catalog entry: version, URL, digest | `.claude-plugin/marketplace.json` | maintainers only; an `archive` entry must match a published artifact |
| `README.md`, `SUPPORT.md`, `CONTRIBUTING.md` | here | yes |

If you send a documentation fix as a pull request against `docs/`, it will be
overwritten by the next sync. That is not a judgement of the fix; open the issue
and it gets made at the source, where it also reaches the website.

## Before you open a pull request

```bash
claude plugin validate .
```

It is offline and takes a second. A manifest that does not validate is a
marketplace that fails to load for everyone who has added it.

## Reporting a bug

See [SUPPORT.md](SUPPORT.md). Security reports go to email, never to an issue.
