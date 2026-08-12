# Compact notation: JavaScript and TypeScript

Read this before writing notation. The expander refuses node names it does not
know, so a guess costs a turn rather than a wrong file — but it still costs a
turn.

TypeScript works through the same emitter: type annotations live inside the
`( … )` parameter text and inside `{ … }`, which are copied verbatim.

## Operators

| Operator | Meaning |
| --- | --- |
| `>` | descend: everything after becomes a child, and **stays** a child until a group closes |
| `+` | sibling at the current level |
| `( … )` | group, to climb back out of a `>` and to repeat a run with `*N` |
| `*N` | repeat, 1 to 500 |
| `$` / `$$` | the 1-based repetition index, plain / zero-padded to two digits |
| `[ … ]` | the node's subject: a name, a condition, a binding |
| `( … )` | after a name: parameters, verbatim, annotations included |
| `{ … }` | literal text: an expression, a value, a statement |

`>` staying down is the rule that catches people out. Give each sibling that has
children of its own a group of its own — see the worked example.

## Nodes

`exp` prefixes any declaration to export it: `expfn`, `expcls`, `exparrow`,
`expconst`, `explet`, `expafn`.

| Notation | Expands to |
| --- | --- |
| `imp[node:fs]` | `import "node:fs";` |
| `imp[node:fs\|{ readFile }]` | `import { readFile } from "node:fs";` |
| `imp[react\|React]` | `import React from "react";` |
| `imp[path\|* as path]` | `import * as path from "path";` |
| `cls[Cache]` | `class Cache {` |
| `cls[Cache:Base]` | `class Cache extends Base {` |
| `fn[name](a, b = 1)` | `function name(a, b = 1) {` |
| `afn[name](a)` | `async function name(a) {` |
| `arrow[name](a, b)` | `const name = (a, b) => {` … `};` |
| `aarrow[name](a)` | `const name = async (a) => {` … `};` |
| `meth[get](key)` | `get(key) {` — inside a class |
| `ameth[get](key)` | `async get(key) {` |
| `if[x > 0]` | `if (x > 0) {` |
| `elif[x > 0]` | `} else if (x > 0) {` |
| `else` | `} else {` |
| `for[const x of xs]` | `for (const x of xs) {` |
| `while[running]` | `while (running) {` |
| `switch[kind]` | `switch (kind) {` |
| `try` / `catch[err]` / `finally` | the three block headers |
| `ret{value}` / `ret` | `return value;` / `return;` |
| `const[LIMIT]{5}` | `const LIMIT = 5;` |
| `let[i]{0}` / `var[x]{1}` | `let i = 0;` / `var x = 1;` |
| `#{why}` | `// why` |
| `line{anything}` | that text, verbatim, at the current indent |

Everything after `|` in an import is the clause, written as-is. That single rule
covers default, named and namespace imports without the expander guessing which
one was meant.

## What the expander does for you

- **Closes every block**, with `}` — and with `};` after an arrow function,
  because that is what a formatter writes and generated code should not arrive
  needing a diff.
- **Joins continuations**: `} else {`, `} catch (err) {`, `} finally {` land on
  one line, again matching what a formatter would do.
- **Indents two spaces** per level; `--indent 4` if the project uses four.

It does **not** validate the result. Python gets a real syntax check because
`compile()` is in the standard library; there is no equivalent for JavaScript
without a dependency, and this stays dependency-free. Run the project's own
linter or `tsc` afterwards.

## Worked example

```
imp[node:fs/promises|{ readFile }]
+(expcls[Cache:Base]
  >(meth[constructor](ttl)>line{super();}+line{this.map = new Map();})
  +(ameth[get](key)>(if[!this.map.has(key)]>ret{null})+ret{this.map.get(key)}))
+(fn[main]()>(try>line{await run();})+(catch[err]>line{console.error(err);}))
```

```javascript
import { readFile } from "node:fs/promises";
export class Cache extends Base {
  constructor(ttl) {
    super();
    this.map = new Map();
  }
  async get(key) {
    if (!this.map.has(key)) {
      return null;
    }
    return this.map.get(key);
  }
}
function main() {
  try {
    await run();
  } catch (err) {
    console.error(err);
  }
}
```

Note the parentheses around `constructor` and around `get`. Without them, `>`
would descend into `constructor` and never come back, and `get` would be defined
inside it. In JavaScript that is legal, so **nothing would raise** — you would
get a class with one method instead of two. Group every sibling that has its own
children.

## TypeScript

Annotations ride along inside the parameter text and the value text:

```
expfn[parse](input: string, strict = false)>ret{JSON.parse(input) as Config}
+expconst[MAX]{100 as const}
```

For an interface or a type alias, use `line{…}` — they have no structure worth
abbreviating:

```
line{export interface Config { retries: number; timeout: number }}
```

## When not to use this at all

Ordinary JavaScript is fine and usually cheaper in attention. Reach for notation
when the file has **repetitive structure**: a class of many similar methods, a
batch of route handlers, a set of parallel wrappers. For one short function,
write the function.

## Read the file afterwards

The expander wrote source you have not seen, and its receipt says so. Read it
before editing — `Edit` needs `old_string` to match what is on disk, and what is
on disk is the expansion.
