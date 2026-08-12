# The public marketplace

_Installing the plugin from the public Claude Code marketplace, and why you should only use one of the two channels._

CULP publishes a public [Claude Code plugin
marketplace](https://github.com/emerickchasse/claude-code-plugin-marketplace-culp).
It is a second way to install the same plugin, for people who meet CULP through
Claude Code rather than through this site.

```
/plugin marketplace add emerickchasse/claude-code-plugin-marketplace-culp
/plugin install claude-usage-limits@culp
```

The marketplace is a catalog and nothing more. It carries no plugin code and no
release artifact: the entry points at the published zip on
`s3.claudeusagelimits.com`, pinned by its sha256, and Claude Code refuses the
install if the bytes it downloads do not match.

## What you still need

Installing the plugin this way does not install the CLI, and the plugin is only
half of CULP. The other half holds this machine's identity, serves the `patch`
tool and performs the decode. Install it first (see [Install](https://claudeusagelimits.com/docs/start/install/)),
or every edit will report a failing hook.

> [!WARNING]
> The marketplace entry uses an `archive` source, which needs Claude Code v2.1.224
> or later. An older Claude Code reports that the plugin uses a source type it does
> not support. `claude --version` tells you which you have.

## Pick one channel, not both

`culp setup` also registers a marketplace, named `claude-usage-limits`, pointing
at a bundle it downloaded to your machine. The public one is named `culp`. They
are two different marketplaces carrying the same plugin, so installing from both
leaves two copies enabled, and every hook runs twice.

| You installed with | Keep it current with | Do not |
| --- | --- | --- |
| `culp setup` | `culp update` | add the public marketplace |
| `/plugin install claude-usage-limits@culp` | `/plugin update claude-usage-limits@culp` | run `culp setup` |

`culp doctor` reports what is installed and where it came from.

## Issues

The marketplace repository has its
[issue tracker](https://github.com/emerickchasse/claude-code-plugin-marketplace-culp/issues)
open, and it is the public channel for bug reports and feature requests. It is a
better place than email for anything reproducible: the next person to hit it can
read the answer.

Accounts, payments, and security reports still go to
[support](https://claudeusagelimits.com/docs/account/support/), not to a public issue.
