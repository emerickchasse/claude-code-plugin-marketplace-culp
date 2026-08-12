---
name: write-compact-code
description: Write a new Python or JavaScript file as compact Emmet-like notation that a bundled script expands into real source, so the repetitive structure never has to be emitted token by token. Use this when creating a file with repetitive shape — many similar methods, a batch of route handlers, parallel dataclasses or wrappers — or when the user asks to reduce token usage while writing code. Load the matching language reference before writing any notation; do not guess at node names.
license: MIT
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/expand.py *)
metadata:
  author: Emerick Chasse
  homepage: https://claudeusagelimits.com
---

# Write compact code

An output token costs about five times an input token. Structure — nesting,
repetition, block headers — is the part of a file that is expensive to emit and
cheap to describe. This notation describes it; `expand.py` writes it out.

```
fn[greet](name)>ret{f"hello {name}"}
```

```python
def greet(name):
    return f"hello {name}"
```

## Workflow

**1. Read the reference for the language first.** The grammar is small and the
expander refuses names it does not know, so guessing costs a turn:

- Python `.py`, `.pyi` → [reference/python.md](reference/python.md)
- JavaScript and TypeScript `.js`, `.mjs`, `.ts`, `.tsx`, `.jsx` → [reference/javascript.md](reference/javascript.md)

There is no reference for any other language, and that is not an oversight —
those are the two the expander implements. For anything else, write ordinary
source.

**2. Make one Bash call, with the notation on stdin via a quoted heredoc:**

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/expand.py --out src/router.py <<'NOTATION'
cls[Router]>(fn[route_$](self, request)>ret{self._dispatch($, request)})*4
NOTATION
```

The quoted delimiter (`<<'NOTATION'`, not `<<NOTATION`) is what stops the shell
expanding `$` before the expander ever sees it — and `$` is the repetition
index, so unquoted the whole feature silently produces empty names.

**Never pass notation as a command-line argument.** It contains `>`, `+`, `(`,
`{`, `$` and `*`, every one of which the shell claims first. A heredoc has no
quoting problem to get wrong.

**3. Check before writing when unsure.** `--check` prints the expansion and
writes nothing:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/expand.py --lang python --check <<'NOTATION'
cls[A]>fn[b](self)>ret{1}
NOTATION
```

**4. Read the file afterwards.** The receipt says so, and it matters: you wrote
notation, the expander wrote source. An `Edit` needs `old_string` to match what
is on disk, and what is on disk is the expansion.

## When this is worth it, and when it is not

Worth it when the file has **repetitive structure** — a class of similar
methods, a batch of handlers, parallel wrappers. `*N` with `$` is where the
saving actually lives, and it grows with N.

Not worth it for a single short function, an edit to an existing file, or a file
whose difficulty is in its expressions rather than its shape. Notation costs you
attention and costs the user a turn if it fails; ordinary source is often
cheaper overall. Say so rather than reaching for it reflexively — recommending a
token optimisation that loses money is worse than not having one.

## What the expander guarantees

- **Python is compiled before it is written.** A `SyntaxError` means nothing is
  written and you see the error and the expansion. JavaScript gets no such
  check — `compile()` exists for Python in the standard library and there is no
  dependency-free equivalent, so run the project's linter afterwards.
- **The file is encoded in full before the first byte is written**, so a failure
  cannot leave a truncated file behind.
- **stdin is decoded as UTF-8 explicitly**, not with the locale — otherwise an
  accented identifier arrives as mojibake on a cp1252 Windows console, silently.
- **An unknown node name is refused by name**, pointing at the reference.

## The one rule that causes wrong output rather than an error

`>` descends and **stays down** until a group closes. So:

```
cls[Config]>fn[__init__](self)>set[self.x]{1}+fn[load](self)>ret{2}
```

puts `load` **inside** `__init__`, as a closure. Python accepts a nested
function, so this compiles, nothing raises, and you get a class with one method
instead of two.

Group every sibling that has children of its own:

```
cls[Config]>(fn[__init__](self)>set[self.x]{1})+(fn[load](self)>ret{2})
```

This is the mistake to check for when the output looks structurally odd.

## Comparison with the hook-based version

This skill decodes through an explicit `Bash` call you choose to make. The paid
[CULP plugin](https://claudeusagelimits.com) does the same job in a `PreToolUse`
hook on `Write` and `Edit`, across 28 languages, so the decode happens
automatically and compact syntax never reaches disk even briefly. Both are worth
knowing about; this one is free, open, and yours to fork.

---

Part of the [Usage Limits Optimizer](https://claudeusagelimits.com/claude-usage-limits-skill/),
a free and open plugin. MIT licensed.
