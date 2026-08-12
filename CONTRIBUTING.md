# Contributing

The most useful contribution to this repository is a good issue. The plugins it
catalogs are developed elsewhere, so a pull request here can only change the
catalog or the documentation copy — and the documentation copy is generated.

## What a pull request here can change

| Change | Where | Accepted |
| --- | --- | --- |
| A typo or an error in the documentation | not here — the copy under `docs/` is generated from the site source | file an issue naming the page and the sentence |
| The catalog entry: version, URL, digest | `.claude-plugin/marketplace.json` | maintainers only; it must match a published artifact |
| `README.md`, `SUPPORT.md`, `CONTRIBUTING.md` | here | yes |
| Plugin code, a new plugin, a vendored copy | nowhere in this repository | no — see [CLAUDE.md](CLAUDE.md) |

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
