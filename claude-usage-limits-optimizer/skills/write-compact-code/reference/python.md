# Compact notation: Python

Read this before writing notation. Guessing at node names produces an error
rather than a wrong file — the expander refuses anything it does not know — but
a refused call still costs a turn.

## Operators

| Operator | Meaning |
| --- | --- |
| `>` | descend: everything after it becomes a child, and **stays** a child until a group closes |
| `+` | sibling at the current level |
| `( … )` | group, so you can climb back out of a `>` and so `*N` can repeat a run |
| `*N` | repeat, 1 to 500 |
| `$` | the current repetition index, 1-based |
| `$$` | the same index, zero-padded to two digits |
| `[ … ]` | the node's subject: a name, a condition, a target |
| `( … )` | after a name: parameters, written exactly as they appear in the signature |
| `{ … }` | literal text: an expression, a message, a docstring |
| `\}` | a literal closing brace inside `{ … }` |

`>` staying down is the one rule that surprises people. `cls[A]>fn[x]+fn[y]`
puts **both** methods in the class. To leave, close a group:
`(cls[A]>fn[x])+fn[y]` puts `y` at module level.

Braces nest, so `line{d = {"a": 1}}` is read whole and needs no escaping. Only a
brace that would close the block early needs `\}`.

## Nodes

| Notation | Expands to |
| --- | --- |
| `imp[pathlib]` | `import pathlib` |
| `imp[pathlib\|Path]` | `from pathlib import Path` |
| `imp[typing\|Any, Iterator]` | `from typing import Any, Iterator` |
| `cls[Repo]` | `class Repo:` |
| `cls[Repo:Base]` | `class Repo(Base):` |
| `fn[name](a, b=1)` | `def name(a, b=1):` |
| `afn[name](a)` | `async def name(a):` |
| `dec[property]` | `@property` |
| `dec[lru_cache](maxsize=8)` | `@lru_cache(maxsize=8)` |
| `doc{One line.}` | `"""One line."""` |
| `if[x > 0]` | `if x > 0:` |
| `elif[x < 0]` | `elif x < 0:` |
| `else` | `else:` |
| `for[item in items]` | `for item in items:` |
| `while[running]` | `while running:` |
| `with[open(p) as f]` | `with open(p) as f:` |
| `try` | `try:` |
| `except[ValueError as e]` | `except ValueError as e:` |
| `except` | `except:` |
| `finally` | `finally:` |
| `ret{value}` / `ret` | `return value` / `return` |
| `yield{value}` | `yield value` |
| `raise[ValueError]{"empty"}` | `raise ValueError("empty")` |
| `set[self.root]{root}` | `self.root = root` |
| `pass` | `pass` |
| `#{why this matters}` | `# why this matters` |
| `line{anything at all}` | that text, verbatim, at the current indent |

A block node with no children gets a `pass`, because an empty suite is a syntax
error and a silent one is worse than a stub.

## The escape hatch is the point

`line{…}` writes any statement verbatim. The grammar covers **structure** —
nesting, repetition, block headers — because that is what is expensive to emit
and cheap to describe. It deliberately does not cover expressions,
comprehensions, match statements or f-string minutiae, and it does not need to:
those go in `line{…}` and cost exactly what they would have cost anyway.

If you find yourself wanting a node that does not exist, use `line{…}`. Do not
invent notation — the expander will refuse it by name.

## Worked example

```
imp[json]+imp[pathlib|Path]
+(cls[Config]>doc{Settings read once at startup.}
  +(fn[__init__](self, path: Path)>set[self._path]{path}+set[self._cache]{None})
  +(fn[load](self)>(try>ret{json.loads(self._path.read_text())})+(except[json.JSONDecodeError as e]>line{logger.warning("bad config: %s", e)}+ret{ {} })))
```

```python
import json
from pathlib import Path
class Config:
    """Settings read once at startup."""
    def __init__(self, path: Path):
        self._path = path
        self._cache = None
    def load(self):
        try:
            return json.loads(self._path.read_text())
        except json.JSONDecodeError as e:
            logger.warning("bad config: %s", e)
            return {}
```

Every method is wrapped in its own group, and that is not decoration. Drop the
parentheses around `__init__` and this happens:

```
+cls[Config]>doc{…}+fn[__init__](self, path: Path)>set[self._path]{path}+fn[load](self)>…
```

```python
    def __init__(self, path: Path):
        self._path = path
        def load(self):          # <- inside __init__, not the class
```

`>` descended into `__init__` and stayed there, so `load` became a closure. The
expander compiled the result, and in this case Python happened to accept it —
a nested function is legal — so **nothing raised**. That is the failure mode to
watch for: a grouping mistake usually produces valid code that is wrong, not
invalid code that is caught.

The habit that avoids it: one group per sibling whenever siblings each have
children of their own.

## Read the file afterwards

The expander wrote source you have not seen. Its receipt says so. Read the file
before editing it — an `Edit` needs `old_string` to match what is on disk, and
what is on disk is the expansion, not the notation.

## When not to use this at all

Ordinary Python is fine, and often cheaper in attention than notation. Reach for
notation when a file has **repetitive structure** — many similar methods, a
long class of handlers, a batch of dataclasses. For a single ten-line function,
just write the function.
