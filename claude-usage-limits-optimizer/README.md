# Usage Limits Optimizer — a free Claude Code skill set

Six skills that make a Claude Code session fit inside your **Claude usage
limits**. Free, MIT, no account, no telemetry, and the code is right here in
this directory.

```
/plugin marketplace add emerickchasse/claude-code-plugin-marketplace-culp
/plugin install claude-usage-limits-optimizer@culp
```

Then, in any project:

```
/stretch-usage-limits
```

## The one that people install it for

Claude Code hands your status line the live rate-limit windows. Almost nobody
knows they are there, because they sit behind a menu. Put them at the bottom of
the terminal instead:

```
Opus  ▓▓░░░░░░░░  28%   5h 24% (2h10m)   wk 41% (3d11h)   $0.55
      └ context      └ 5-hour window  └ weekly window  └ session cost
```

That is `show-usage-limits`. Hitting a limit stops being a surprise and starts
being something you watched approach, early enough to switch model or clear a
stale session.

## What is in it

| Skill | What it does |
| --- | --- |
| `/stretch-usage-limits` | The hub. Reads `/usage` and `/context`, works out which cause is actually yours, and routes to the fix. Start here. |
| `/show-usage-limits` | Puts the 5-hour and weekly windows in your status line, with colour thresholds set early enough to act on. |
| `/count-tokens` | Measures what your `CLAUDE.md` and skills cost **on every turn of every session**, as a share of the context window. |
| `/optimize-claude-md` | Splits a memory file into the rules that earn their place and the reference material that should load on demand. Includes an annotated template. |
| `/delegate-to-subagents` | When delegation actually saves tokens, when it costs more, and which model to send each kind of work to. |
| `/optimize-prompt` | Turns "improve this codebase" into a brief that names a target, before a wide scan happens. |
| `/write-compact-code` | Writes repetitive Python and JavaScript files as compact notation that a bundled script expands into real source. |

## Three facts the skills are built on

**A limit window is shared across models.** On Pro, Max, Team and Enterprise,
usage draws from a rolling 5-hour window and a weekly window, and both are shared
across every model. Switching to Sonnet with `/model` does **not** restore access
once a window is spent. This is the single most common misunderstanding about
Claude usage limits, and it is why "just use a cheaper model" is advice about
spending less *within* a window, not about getting a new one.

**Everything is re-read on every turn.** Claude Code sends the whole conversation
with each request, and each tool call sends another request carrying it again.
Prompt caching makes that cheap rather than free. A one-line question at 5pm in a
session opened at 9am still carries the whole day.

**Output costs ~5× input and ~50× cached input.** That ratio decides what is
worth fixing. Not re-emitting text you already read: worth it. Shaving words off
your own prompts: almost never.

## Requirements

- Claude Code with plugin support.
- **`python3` on `PATH`.** Every script here is standard-library Python with zero
  dependencies. Where the name `python3` does not exist, the `UserPromptSubmit`
  hint is inactive; every skill still works when invoked.

Nothing here sends anything anywhere. The only network call in the whole plugin
is optional: `count-tokens --exact` calls Anthropic's own free `count_tokens`
endpoint, and only if you set `ANTHROPIC_API_KEY` and pass the flag.

## What it deliberately does not do

It does not change your plan, raise a limit, or reset a window. Nothing here
touches Anthropic's accounting — it changes how much work fits inside it. If you
are hitting a weekly limit every week on real work, the honest answer is a bigger
plan or usage credits, and no amount of token discipline substitutes for that.

## Relationship to the paid plugin

This is published by [CULP](https://claudeusagelimits.com), which also sells
`claude-usage-limits` — a plugin that does some of the same jobs automatically
rather than when invoked: compact-code decoding in a `PreToolUse` hook across 28
languages, a `patch` tool that edits a region without quoting it back, delegated
`Glob`/`Grep`, and a `CLAUDE.md` splitter. Where a skill here has a paid
counterpart, its page says so and says what the difference is.

You do not need it to use this. Fork this, ship it in your own marketplace, take
the parts you like — that is what the MIT licence is for.

## Contributing

Issues and pull requests against this directory are welcome. See
[CONTRIBUTING.md](../CONTRIBUTING.md) in the repository root.

## Licence

MIT. See [LICENSE](LICENSE).
