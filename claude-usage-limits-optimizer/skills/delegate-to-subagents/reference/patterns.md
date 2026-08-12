# Delegation patterns

Four shapes that reliably pay for themselves, with the briefs written out. Each
one is followed by the failure mode that makes the same shape cost more than it
saves — those are the parts worth reading twice.

## 1. Isolate verbose output

The strongest case. The subagent reads a large volume, discards it with its own
context, and returns a few lines.

> Use a subagent to run the full test suite. Return only the failing tests: for
> each, the test name, the assertion that failed, and the two or three lines of
> output that show why. Do not include passing tests, the summary line, or setup
> logs.

> Use a subagent to read the CHANGELOG and migration guide for version 4 of this
> library and answer one question: what breaks for code that calls `render()`
> with a callback? Quote the relevant passage and give its heading. Do not
> summarise the rest of the release.

**Fails when** the brief says what to do but not what to return. "Run the tests
and tell me what happened" gets you the output pasted back, and you have paid
for it twice — once in the subagent and once in your own context.

## 2. Fan out over independent parts

Several things to look at that do not depend on each other. Send them in one
message with multiple tool uses so they run concurrently rather than in series.

> Audit these three modules in parallel, one subagent each: `auth/`, `billing/`,
> `notifications/`. For each, report only functions that take user input and
> reach a database call without validating it. Give `file:line` and the input
> path. If a module has none, say so in one line.

The per-module briefs are identical in shape and differ only in scope, which is
what makes this safe to parallelise: no subagent needs another's answer.

**Fails when** the parts are not actually independent. If module B's audit
depends on a convention discovered in module A, the parallel version produces
three inconsistent answers and you resolve the conflict yourself — for the price
of three startups.

**Also fails on volume.** All the results land in your context together. Ten
subagents each returning two pages is a context problem wearing a
context-saving costume. Ask for findings, cap the shape ("at most five per
module"), and prefer fewer, better-scoped agents.

## 3. Chain: find, then act

Two stages where the second only needs the first's conclusion, not its evidence.

> Use a subagent to find every call site of `legacy_client.post()` in this repo.
> Return a plain list of `file:line`, nothing else.
>
> [then, with the list in hand]
>
> Now migrate those call sites to `client.request("POST", …)`, one subagent per
> file, three at a time.

The search subagent may open eighty files; you receive a list. The migration
subagents each open one.

**Fails when** you re-derive the first stage's work. Reading all eighty files
yourself afterwards to check the list spends exactly what the delegation saved.
If you do not trust the list, that is a reason to write a better brief, not to
repeat the search.

## 4. Enforce a boundary

Delegation as a constraint rather than as a context saving.

> Use a read-only subagent to review the working-tree diff for correctness bugs.
> It must not edit files or run commands that change state. Report each finding
> as `file:line`, the concrete input that triggers it, and the wrong result.
> Skip style and naming.

Here the token argument is secondary; the point is that a reviewer that cannot
write cannot "helpfully" fix something mid-review and hand you an unreviewed
change.

## Briefs: what has to be in them

A subagent sees none of your conversation, none of the files you have read, and
none of the decisions already made. Every brief carries:

| Include | Because |
| --- | --- |
| The concrete target — paths, not "the auth code" | It cannot ask you which directory you meant |
| The output shape, and its bound | This is what decides whether the delegation saved anything |
| Constraints that are not in `CLAUDE.md` | It loads `CLAUDE.md`, so do not repeat that; do repeat "ignore `vendor/`" if that lives only in your head |
| What *not* to do | "Do not fix what you find" is the difference between a review and a surprise |

The built-in `Explore` and `Plan` agents are the exception in one direction: they
skip `CLAUDE.md` and git status, so any project rule that matters to them has to
be restated in the brief.

## When the answer is no subagent at all

- The question is about something already in the conversation → `/btw`, which
  sees the full context, has no tools, and leaves no trace in history.
- One file, one edit → do it directly. The briefing costs more than the work.
- You will iterate on the result → the main conversation, where you can.
