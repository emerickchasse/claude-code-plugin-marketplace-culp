---
name: count-tokens
description: Measure how many tokens a file costs Claude, and what share of the context window it occupies. Use this whenever the user asks how big their CLAUDE.md is, whether a file is too long for context, what is eating their context window, how many tokens something costs, or before advising anyone to shorten a file — measure first, because guesses about file size in tokens are routinely off by a factor of two. Also use it when the user wonders why a fresh session already feels full.
license: MIT
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/count_tokens.py *)
metadata:
  author: Emerick Chasse
  homepage: https://claudeusagelimits.com
---

# Count tokens

The point of measuring is to stop people trimming the wrong file. A 400-line
`CLAUDE.md` sounds enormous and may cost 3,000 tokens; a single vendored
`package-lock.json` someone pasted once costs more than a week of memory files.
Character counts and line counts both mislead, in different directions, so
measure before recommending anything.

## Run it

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/count_tokens.py
```

With no arguments it finds the files Claude Code loads into **every** session —
`CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, and the project's
`.claude/skills/*/SKILL.md` — and reports each one against the context window.
Pass paths to count anything else:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/count_tokens.py src/app.ts docs/*.md
python3 ${CLAUDE_SKILL_DIR}/scripts/count_tokens.py --json CLAUDE.md   # for scripting
python3 ${CLAUDE_SKILL_DIR}/scripts/count_tokens.py --window 1000000   # extended context
```

## The number is an estimate, and say so

There is no public tokenizer for Claude. The script counts characters against a
per-content-class ratio — prose packs more characters into a token than code,
and serialised data packs the fewest — and is accurate to roughly ±12% per file.
That is close enough to decide whether something is worth restructuring, and not
close enough to quote as a fact.

Report it the way the script does: with a `~`, and as a **percentage of the
window**, which is the figure that means something. "4,180 tokens" is trivia;
"2.1% of your context, on every turn of every session" is a decision.

**For an authoritative number**, `--exact` calls Anthropic's `count_tokens`
endpoint, which is free and model-specific. It needs `ANTHROPIC_API_KEY` in the
environment. Most people running Claude Code on a subscription do not have one
set, and that is fine — the estimate is what the tool is for. Without a key the
script says so and estimates rather than failing.

**Never reach for `tiktoken`** or a GPT tokenizer to do this. It is a different
tokenizer: it undercounts Claude by roughly 15-20% on English and considerably
more on code, which is the direction that makes an oversized file look safe.

## Reading the result

The line that matters is the total marked **always loaded**. Those tokens are
paid on every turn of every session in that project, before the user types
anything, whether or not the task has anything to do with what the file says.

Rough bands, for a 200K window:

| Always-loaded total | What to say |
| --- | --- |
| Under 2,000 | Fine. Do not spend the user's time here. |
| 2,000 - 5,000 | Worth a look if it is mostly reference material rather than rules. |
| Over 5,000 | Worth restructuring — see [`optimize-claude-md`](../optimize-claude-md/SKILL.md). |

Resist the urge to recommend trimming on principle. Input tokens are the cheap
side of the ledger and cached input is cheaper still; a memory file that earns
its place by preventing one wrong approach per session has already paid for
itself several times over. The case for shrinking it is when it holds reference
material that only matters occasionally — that belongs in a skill, which loads
on demand.

---

Part of the [Usage Limits Optimizer](https://claudeusagelimits.com/claude-usage-limits-skill/),
a free and open plugin. MIT licensed.
