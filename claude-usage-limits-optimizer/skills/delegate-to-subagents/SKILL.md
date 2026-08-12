---
name: delegate-to-subagents
description: Decide whether to delegate work to a subagent, and pick the right agent type and model when you do — so verbose output stays out of the main context instead of being paid for on every later turn. Use this whenever a task will produce output you will not reference again (test runs, log files, wide searches, dependency audits, doc reading), when planning work that fans out across many files or modules, when the user asks how to use subagents or agents effectively, or when a session's context is filling up with tool results. Also use it to decide *against* delegating, which is often the right answer.
license: MIT
metadata:
  author: Emerick Chasse
  homepage: https://claudeusagelimits.com
---

# Delegate to subagents

A subagent runs in its own context window and returns only its summary. The
verbose middle — the 900-line test output, the forty files it opened to find
three — is paid for once, in a context that is then thrown away, instead of
riding along in the main conversation on every subsequent turn.

That is the entire benefit, and it is conditional. Delegation is not free, and
recommending it reflexively is how a token-saving habit turns into a token cost.

## The arithmetic, because it decides the answer

A subagent's context does not start empty. Before it reads anything it loads:

- its own system prompt, plus the environment details Claude Code appends;
- the delegation message you wrote;
- **every level of the CLAUDE.md hierarchy** the main conversation loads — user,
  project, local, managed policy;
- a git status snapshot;
- any skills named in its `skills` frontmatter, in full.

So a project with a 10,000-token `CLAUDE.md` pays roughly 10,000 tokens *per
subagent*, before the work starts. Delegation pays off when:

```
tokens the subagent reads and discards   >   startup + the summary it returns
```

Two consequences worth saying out loud:

- **A big `CLAUDE.md` makes delegation worse**, not better. If someone is
  spawning subagents to control context and their memory file is large, fix the
  memory file first — see [`optimize-claude-md`](../optimize-claude-md/SKILL.md)
  and measure it with [`count-tokens`](../count-tokens/SKILL.md).
- **`Explore` and `Plan` skip CLAUDE.md and git status entirely.** They are the
  only two that do. For a pure search, `Explore` starts materially cheaper than
  `general-purpose`, and that difference is the whole margin on small searches.

## Delegate when

- **The output is verbose and disposable.** Test suites, build logs, `grep`
  across a large tree, reading long documentation to answer one question. This
  is the strongest case by a distance.
- **The work fans out and the parts are independent.** Three modules to audit,
  twenty files to check for one pattern, several candidate approaches to price.
  Send them in a single message with multiple tool uses so they run at once.
- **You need to enforce a boundary.** A read-only reviewer, an agent with no
  network tools, an agent restricted to one MCP server.

## Do not delegate when

- **The task needs back-and-forth.** A subagent starts fresh, cannot see the
  conversation, and cannot ask a clarifying question mid-task. Anything you
  would iterate on belongs in the main conversation.
- **Later phases need the same context.** Planning, implementing and testing one
  feature share almost everything; splitting them means re-establishing context
  three times.
- **It is a quick, targeted change.** Two file reads and an edit costs less done
  directly than briefed, delegated, summarised and read back.
- **The question is about something already in the conversation.** Use `/btw`:
  it sees the full context, has no tool access, and its answer is not added to
  history.
- **Many subagents would each return a long report.** Their results all land in
  the main context. Ten detailed reports is a context problem wearing a
  context-saving costume — ask for findings, not narratives.

## Choosing the agent and the model

`general-purpose` is the flexible default and is the one where the model choice
is yours to make. Match the model to the work, not to the session:

| Work | Model | Why |
| --- | --- | --- |
| Search, grep, file triage, "which file does X" | `haiku` | It is retrieval; the reasoning is trivial and the volume is high |
| Reading docs to answer a specific question | `haiku` | Same shape |
| Running tests and reporting failures | `haiku` | Reading output is not the hard part |
| Reviewing a diff for real bugs | `sonnet` | Judgement, bounded scope |
| Designing an approach, weighing trade-offs | `inherit` | Do not downgrade the thinking you were asked for |

Detail, with the exact frontmatter fields and how model resolution actually
works: [reference/model-choice.md](reference/model-choice.md).

## Writing the delegation

The subagent sees none of your conversation, so the brief has to carry
everything. Worked, copyable examples for each of the strong cases —
verbose-output isolation, parallel fan-out, chained review, and the read-only
boundary — are in [reference/patterns.md](reference/patterns.md).

The two habits that decide whether delegation was worth it:

1. **Say what to return, not just what to do.** "Report only the failing tests
   with their error messages" gets you three lines; "run the test suite" gets you
   the suite's entire output pasted into your context, and you have paid twice.
2. **Commit to the delegation.** Re-deriving the subagent's findings afterwards
   spends the tokens you delegated to avoid, plus the ones you spent delegating.

## Limits worth knowing before you plan around them

- **20 concurrent** subagents per session by default; beyond that, spawning
  fails with an error that tells Claude not to retry.
- **Three layers deep** by default — a subagent can spawn its own, and at the
  limit the `Agent` tool is withheld.
- **Subagents inherit the session's extended-thinking setting**, and their
  context window is sized by *their* model, not the parent's. Delegating to a
  smaller-window model gives that subagent the smaller window.

---

Part of the [Usage Limits Optimizer](https://claudeusagelimits.com/claude-usage-limits-skill/),
a free and open plugin. MIT licensed.
