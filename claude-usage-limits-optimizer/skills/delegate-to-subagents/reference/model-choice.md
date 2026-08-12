# Choosing a model for a subagent

Delegating to a cheaper model is the one lever here that reduces spend without
reducing anything the user asked for — the subagent's job is usually retrieval,
and retrieval does not need the model you picked for the reasoning.

## How the model is actually resolved

Claude Code takes the first of these that is set:

1. `CLAUDE_CODE_SUBAGENT_MODEL` in the environment;
2. the `model` passed on that specific invocation;
3. the `model` in the subagent definition's frontmatter;
4. the main conversation's model.

Two details that trip people up:

- Setting `CLAUDE_CODE_SUBAGENT_MODEL` to `inherit` is the same as leaving it
  unset — resolution continues down the list. It does **not** force inheritance.
- A per-invocation `model` sticks when the subagent is resumed or sent a
  follow-up, so a Haiku searcher stays on Haiku when you ask it one more thing.

If an organisation's `availableModels` allowlist blocks the value, Claude Code
substitutes rather than failing, and in an interactive session says which model
it actually used. Read that warning rather than assuming your choice took.

## What to send where

| Work | Model | Why |
| --- | --- | --- |
| Search, grep, "which file defines X", triage | `haiku` | Retrieval. High volume, trivial judgement. |
| Reading long docs to answer one question | `haiku` | Same shape: the cost is in reading, not deciding. |
| Running tests, builds, linters; reporting failures | `haiku` | Extracting failures from output is mechanical. |
| Reviewing a diff for correctness bugs | `sonnet` | Real judgement, but a bounded surface. |
| Auditing a module for a class of bug | `sonnet` | Needs to reason about what could go wrong. |
| Designing an approach, weighing trade-offs | `inherit` | Do not quietly downgrade the thinking that was asked for. |
| Anything whose output you will act on without checking | `inherit` | If you will not verify it, do not economise on it. |

The rule underneath the table: **downgrade when the subagent's job is to look,
not to decide.** A cheap model that returns the wrong three files costs a full
re-run at the expensive one, which is worse than never having delegated.

## Effort, separately from model

`effort` overrides the session's level for that subagent. Thinking tokens bill
as output — the expensive kind — so a `low`-effort searcher on Haiku is roughly
the cheapest useful worker available, and it is the right shape for anything
where the answer is a list.

Raise effort rather than the model when the subagent is under-thinking a task it
otherwise has the capability for; raise the model when it lacks the capability.

## Preloading skills has a price

The `skills` frontmatter field injects a skill's **full content** into the
subagent at startup, not its description. That is the right call for a subagent
whose whole job depends on one procedure, and the wrong call by default —
preloading three skills into a Haiku searcher can cost more than the search.

A subagent can still invoke any project, user or plugin skill through the `Skill`
tool, on demand, which is usually what you want instead.

## The context window follows the model

A subagent's window is sized by *its* model, not the parent's. Delegating a
large-file read to a model with a smaller window gives that subagent the smaller
window, and it will compact or truncate inside its own run without telling you
anything more than a shorter answer.

Check the file size first — [`count-tokens`](../../count-tokens/SKILL.md) — when
delegating something large to a cheaper model.
