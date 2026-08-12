#!/usr/bin/env python3
"""Expand a compact Emmet-like notation into real Python or JavaScript.

Why this exists: an output token costs about five times an input token, and
about fifty times a cached one. Structure - nesting, repetition, boilerplate
headers - is the part of a source file that is expensive to emit and cheap to
describe. This notation describes it; the expander writes it out.

The notation deliberately does not cover the languages. Expressions are written
as themselves, inside `{}`, and `line{...}` emits any statement verbatim. That
is the escape hatch that keeps the grammar small enough to be worth learning:
it earns its keep on shape, not on syntax.

    fn[greet](name)>ret{f"hello {name}"}

        def greet(name):
            return f"hello {name}"

Read reference/python.md or reference/javascript.md for the node tables.

Zero dependencies. Python 3.8+.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

LANG_BY_SUFFIX = {
    ".py": "python", ".pyi": "python",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "javascript", ".tsx": "javascript", ".jsx": "javascript",
}
INDENT_BY_LANG = {"python": "    ", "javascript": "  "}


class NotationError(ValueError):
    """The notation could not be parsed, with the offset that broke it."""


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------

@dataclass
class Node:
    name: str
    attrs: str = ""          # the [...] part
    args: str = ""           # the (...) part
    text: str = ""           # the {...} part
    repeat: int = 1
    children: list["Node"] = field(default_factory=list)
    # A group has no name of its own; it exists to bind repetition to a run of
    # siblings, which is what makes `(fn[a_$]>ret{$})*3` say what it looks like.
    is_group: bool = False


class Parser:
    def __init__(self, source: str) -> None:
        self.source = source
        self.pos = 0

    # -- character helpers -------------------------------------------------

    def peek(self) -> str:
        return self.source[self.pos] if self.pos < len(self.source) else ""

    def skip_space(self) -> None:
        while self.pos < len(self.source) and self.source[self.pos] in " \t\n\r":
            self.pos += 1

    def read_delimited(self, open_char: str, close_char: str) -> str:
        """Read a balanced bracket group, honouring backslash escapes.

        Nesting-aware because a text block legitimately contains braces:
        `line{d = {"a": 1}}` has to survive, and a naive scan to the first `}`
        would cut it in half and produce code that parses but is wrong.
        """
        assert self.peek() == open_char
        start = self.pos
        self.pos += 1
        depth, out = 1, []
        while self.pos < len(self.source):
            char = self.source[self.pos]
            if char == "\\" and self.pos + 1 < len(self.source):
                out.append(self.source[self.pos + 1])
                self.pos += 2
                continue
            if char == open_char:
                depth += 1
            elif char == close_char:
                depth -= 1
                if depth == 0:
                    self.pos += 1
                    return "".join(out)
            out.append(char)
            self.pos += 1
        raise NotationError(
            f"unclosed '{open_char}' opened at offset {start}: "
            f"{self.source[start:start + 40]!r}"
        )

    # -- grammar -----------------------------------------------------------

    def parse(self) -> list[Node]:
        nodes = self.parse_sequence()
        self.skip_space()
        if self.pos < len(self.source):
            raise NotationError(
                f"unexpected {self.source[self.pos]!r} at offset {self.pos}"
            )
        return nodes

    def parse_sequence(self) -> list[Node]:
        """siblings separated by '+', where '>' descends into the rest.

        `a>b+c` puts both b and c inside a - `>` stays down until a group
        closes. That is Emmet's rule and it is the one people already have in
        their fingers; `(a>b)+c` is how you climb back out.
        """
        nodes: list[Node] = []
        while True:
            self.skip_space()
            if not self.peek() or self.peek() in ")":
                break
            node = self.parse_item()
            nodes.append(node)
            self.skip_space()
            char = self.peek()
            if char == ">":
                self.pos += 1
                node.children.extend(self.parse_sequence())
                break
            if char == "+":
                self.pos += 1
                continue
            break
        return nodes

    def parse_item(self) -> Node:
        self.skip_space()
        if self.peek() == "(":
            inner = self.read_delimited("(", ")")
            group = Node(name="", is_group=True, children=Parser(inner).parse())
            group.repeat = self.parse_repeat()
            return group
        return self.parse_node()

    def parse_node(self) -> Node:
        start = self.pos
        while self.pos < len(self.source) and (
            self.source[self.pos].isalnum() or self.source[self.pos] in "_#."
        ):
            self.pos += 1
        name = self.source[start:self.pos]
        if not name:
            raise NotationError(
                f"expected a node name at offset {start}, found "
                f"{self.source[start:start + 20]!r}"
            )
        node = Node(name=name)
        # Order is fixed - [attrs](args){text} - so a misordered node is an
        # error the author sees straight away instead of a silent misparse.
        if self.peek() == "[":
            node.attrs = self.read_delimited("[", "]")
        if self.peek() == "(":
            node.args = self.read_delimited("(", ")")
        if self.peek() == "{":
            node.text = self.read_delimited("{", "}")
        node.repeat = self.parse_repeat()
        return node

    def parse_repeat(self) -> int:
        if self.peek() != "*":
            return 1
        self.pos += 1
        start = self.pos
        while self.pos < len(self.source) and self.source[self.pos].isdigit():
            self.pos += 1
        if start == self.pos:
            raise NotationError(f"'*' needs a count at offset {start}")
        count = int(self.source[start:self.pos])
        if count < 1 or count > 500:
            raise NotationError(f"repeat count {count} out of range (1-500)")
        return count


def substitute(text: str, index: int) -> str:
    """`$` -> the 1-based repetition index, `$$` -> the same, zero-padded."""
    return text.replace("$$", f"{index:02d}").replace("$", str(index))


# --------------------------------------------------------------------------
# Emitters
# --------------------------------------------------------------------------

# An emitter returns (lines, closer). `closer` is None for a plain statement,
# "" for a block closed by indentation alone (Python), and the literal closing
# text otherwise ("}" for a JavaScript block, "};" for an assigned function,
# which is what a formatter would put there and therefore what we should).
Emitted = "tuple[list[str], str | None]"


def _py_block(header: str) -> tuple[list[str], str | None]:
    return [header + ":"], ""


def emit_python(node: Node) -> tuple[list[str], str | None]:
    """Return (lines for this node, how its block closes)."""
    name, attrs, args = node.name, node.attrs, node.args
    # Padding inside {} is how you write a literal dict - `ret{ {} }` - so it
    # has to be allowed, and then removed, or the statement gets a stray space.
    text = node.text.strip() if name != "doc" else node.text

    if name == "cls":
        base, _, parent = attrs.partition(":")
        return _py_block(f"class {base}({parent})" if parent else f"class {base}")
    if name in ("fn", "afn"):
        prefix = "async def" if name == "afn" else "def"
        return _py_block(f"{prefix} {attrs}({args})")
    if name == "dec":
        return [f"@{attrs}" + (f"({args})" if args else "")], None
    if name == "doc":
        if "\n" in text:
            body = "\n".join(text.split("\n"))
            return [f'"""{body}"""'], None
        return [f'"""{text}"""'], None
    if name in ("if", "elif", "while"):
        return _py_block(f"{name} {attrs or text}")
    if name == "for":
        return _py_block(f"for {attrs or text}")
    if name == "with":
        return _py_block(f"with {attrs or text}")
    if name == "except":
        return _py_block("except" + (f" {attrs}" if attrs else ""))
    if name in ("else", "try", "finally"):
        return _py_block(name)
    if name == "ret":
        return [f"return {text}" if text else "return"], None
    if name == "yield":
        return [f"yield {text}" if text else "yield"], None
    if name == "raise":
        return [f"raise {attrs}({text})" if text else f"raise {attrs}"], None
    if name == "set":
        return [f"{attrs} = {text}"], None
    if name == "imp":
        # '|' separates module from names, not ':' - a JavaScript module
        # specifier is routinely 'node:fs', and splitting that on ':' produced
        # `import { fs } from "node"` without complaining.
        module, _, names = attrs.partition("|")
        return [f"from {module} import {names}" if names else f"import {module}"], None
    if name == "pass":
        return ["pass"], None
    if name in ("line", "call"):
        return text.split("\n"), None
    if name == "#":
        return [f"# {text}"], None
    raise NotationError(
        f"unknown Python node {name!r}. The grammar is deliberately small - "
        f"anything it does not cover goes in line{{...}} verbatim. "
        f"See reference/python.md."
    )


def _js_block(header: str, closer: str = "}") -> tuple[list[str], str | None]:
    return [header + " {"], closer


def emit_javascript(node: Node) -> tuple[list[str], str | None]:
    name, attrs, args = node.name, node.attrs, node.args
    text = node.text.strip()
    export = ""
    if name.startswith("exp") and name != "exp":
        export, name = "export ", name[3:]

    if name == "cls":
        base, _, parent = attrs.partition(":")
        header = f"{export}class {base}" + (f" extends {parent}" if parent else "")
        return _js_block(header)
    if name in ("fn", "afn"):
        prefix = "async function" if name == "afn" else "function"
        return _js_block(f"{export}{prefix} {attrs}({args})")
    if name in ("arrow", "aarrow"):
        prefix = "async " if name == "aarrow" else ""
        return _js_block(f"{export}const {attrs} = {prefix}({args}) =>", "};")
    if name in ("meth", "ameth"):
        prefix = "async " if name == "ameth" else ""
        return _js_block(f"{prefix}{attrs}({args})")
    if name in ("if", "while", "switch"):
        return _js_block(f"{name} ({attrs or text})")
    if name == "elif":
        return _js_block(f"else if ({attrs or text})")
    if name == "for":
        return _js_block(f"for ({attrs or text})")
    if name == "catch":
        return _js_block("catch" + (f" ({attrs})" if attrs else ""))
    if name in ("else", "try", "finally"):
        return _js_block(name)
    if name == "ret":
        return [f"return {text};" if text else "return;"], None
    if name in ("let", "const", "var"):
        return [f"{export}{name} {attrs} = {text};"], None
    if name == "imp":
        # Everything after '|' is the import clause, written verbatim. One rule
        # covers default, named and namespace imports without the expander
        # having to guess which one was meant:
        #   imp[node:fs]              -> import "node:fs";
        #   imp[node:fs|{ readFile }] -> import { readFile } from "node:fs";
        #   imp[react|React]          -> import React from "react";
        #   imp[fs|* as fs]           -> import * as fs from "fs";
        module, _, clause = attrs.partition("|")
        if not clause:
            return [f'import "{module}";'], None
        return [f'import {clause} from "{module}";'], None
    if name == "line":
        return text.split("\n"), None
    if name == "#":
        return [f"// {text}"], None
    raise NotationError(
        f"unknown JavaScript node {name!r}. The grammar is deliberately small - "
        f"anything it does not cover goes in line{{...}} verbatim. "
        f"See reference/javascript.md."
    )


EMITTERS = {"python": emit_python, "javascript": emit_javascript}


def render(
    nodes: list[Node], lang: str, indent: str, depth: int = 0, index: int = 1
) -> list[str]:
    """Walk the tree, substituting `$` at emit time.

    `index` is the repetition counter of the nearest enclosing `*N`, threaded
    down rather than baked into a copied subtree. Baking it in was wrong in a
    way that only showed on nesting: `cls[R]>(fn[m_$])*2` had the outer node's
    index burned into the inner one before the group ever counted, so both
    methods came out named `m_1`.
    """
    emit = EMITTERS[lang]
    out: list[str] = []
    for node in nodes:
        for step in range(1, node.repeat + 1):
            # A node that does not itself repeat inherits its parent's counter,
            # so `$` inside a repeated group means what the group is counting.
            current = step if node.repeat > 1 else index
            if node.is_group:
                out.extend(render(node.children, lang, indent, depth, current))
                continue
            resolved = Node(
                name=node.name,
                attrs=substitute(node.attrs, current),
                args=substitute(node.args, current),
                text=substitute(node.text, current),
            )
            lines, closer = emit(resolved)
            out.extend(indent * depth + line for line in lines)
            if node.children:
                out.extend(
                    render(node.children, lang, indent, depth + 1, current)
                )
            elif closer is not None and lang == "python":
                # An empty suite is a syntax error in Python, and a block with
                # no children is usually a stub the author meant to fill in.
                out.append(indent * (depth + 1) + "pass")
            if closer:
                out.append(indent * depth + closer)
    return _join_continuations(out) if lang == "javascript" else out


# `else`, `catch` and `finally` belong on the line that closes the block before
# them. Emitting them on their own line is valid JavaScript, but every common
# formatter moves them, so generated code would arrive already needing a diff.
_CONTINUATIONS = ("else", "catch", "finally")


def _join_continuations(lines: list[str]) -> list[str]:
    out: list[str] = []
    for line in lines:
        stripped = line.lstrip()
        if out and stripped.startswith(_CONTINUATIONS):
            previous = out[-1]
            same_indent = len(previous) - len(previous.lstrip()) == len(line) - len(stripped)
            if previous.lstrip() == "}" and same_indent:
                out[-1] = f"{previous} {stripped}"
                continue
        out.append(line)
    return out


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        prog="expand.py",
        description="Expand compact notation into real source.",
        epilog="Notation is read from stdin. Use a quoted heredoc: <<'EOF'.",
    )
    parser.add_argument("--out", type=Path, help="Write here instead of stdout.")
    parser.add_argument("--lang", choices=sorted(EMITTERS), help="Defaults to --out's extension.")
    parser.add_argument("--indent", type=int, help="Spaces per level.")
    parser.add_argument(
        "--check", action="store_true",
        help="Print the result and exit without writing (Python is also compiled).",
    )
    args = parser.parse_args()

    lang = args.lang
    if not lang and args.out:
        lang = LANG_BY_SUFFIX.get(args.out.suffix.lower())
    if not lang:
        print(
            "Cannot tell which language: pass --lang, or an --out path whose "
            f"extension is one of {', '.join(sorted(LANG_BY_SUFFIX))}.",
            file=sys.stderr,
        )
        return 2

    # Read bytes and decode as UTF-8 explicitly. A piped stdin is otherwise
    # decoded with the locale, and on a cp1252 Windows console that turns an
    # accented identifier into mojibake without raising anything.
    source = sys.stdin.buffer.read().decode("utf-8", errors="replace").strip()
    if not source:
        print("No notation on stdin.", file=sys.stderr)
        return 2

    indent = " " * args.indent if args.indent else INDENT_BY_LANG[lang]
    try:
        nodes = Parser(source).parse()
        lines = render(nodes, lang, indent)
    except NotationError as error:
        print(f"expand: {error}", file=sys.stderr)
        return 1

    text = "\n".join(lines).rstrip() + "\n"

    if lang == "python":
        try:
            compile(text, str(args.out or "<notation>"), "exec")
        except SyntaxError as error:
            print(
                f"expand: the notation expanded to invalid Python "
                f"(line {error.lineno}: {error.msg}). Nothing was written.",
                file=sys.stderr,
            )
            print(text, file=sys.stderr)
            return 1

    if args.check or not args.out:
        sys.stdout.write(text)
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    # Encode first, then write: open("w") truncates before the first byte, so
    # an encoding failure mid-write would leave a zero-length file behind.
    payload = text.encode("utf-8")
    args.out.write_bytes(payload)
    valid = ", syntax valid" if lang == "python" else ""
    print(
        f"expanded {len(lines)} lines of {lang} -> {args.out}{valid}. "
        f"You have not seen this file's contents: read it before editing it."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
