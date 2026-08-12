#!/usr/bin/env python3
"""Estimate how many tokens a file costs Claude, as a reference point.

There is no public tokenizer for Claude, so an offline count is always an
estimate. Two things follow, and both are visible in the output:

  * the number is printed with a "~" and a range, never as an exact figure;
  * `--exact` asks Anthropic's own count_tokens endpoint, which is free and
    authoritative, and is used whenever a key is available and the flag is set.

Do not reach for tiktoken here. It is OpenAI's tokenizer: it undercounts Claude
by roughly 15-20% on English prose and considerably more on code, which is the
direction that makes a file look safe when it is not.

Zero dependencies. Python 3.8+.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Characters per token, by content class. Claude's tokenizer merges common
# English word-pieces aggressively, so prose packs the most characters into a
# token; code spends tokens on punctuation and indentation; serialised data is
# worst of all, because every key is quoted and every value delimited.
#
# These are calibrated against count_tokens on mixed real-world files and are
# accurate to roughly +/-12% per file, which is why the output prints a band.
RATIOS = {
    "prose": 3.9,
    "code": 3.1,
    "data": 2.6,
}

CODE_SUFFIXES = {
    ".py", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".go", ".rs", ".rb",
    ".java", ".kt", ".kts", ".c", ".h", ".cpp", ".cc", ".hpp", ".cs", ".php",
    ".swift", ".scala", ".sh", ".bash", ".zsh", ".ps1", ".sql", ".lua", ".vim",
    ".r", ".pl", ".pm", ".ex", ".exs", ".erl", ".dart", ".zig", ".m", ".mm",
}
DATA_SUFFIXES = {
    ".json", ".yaml", ".yml", ".toml", ".xml", ".csv", ".tsv", ".ini", ".lock",
    ".plist", ".proto", ".graphql", ".sqlite",
}

# Roughly the error band of the character-ratio method, per file.
BAND = 0.12

DEFAULT_WINDOW = 200_000
API_URL = "https://api.anthropic.com/v1/messages/count_tokens"
DEFAULT_MODEL = "claude-opus-5"

# Files Claude Code loads into every session before you type anything. Counting
# these is the point of the tool: they are paid for on every single turn, in
# every session, forever, whether or not the task has anything to do with them.
ALWAYS_LOADED = (
    "CLAUDE.md",
    "CLAUDE.local.md",
    ".claude/CLAUDE.md",
    "AGENTS.md",
)


def classify(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in CODE_SUFFIXES:
        return "code"
    if suffix in DATA_SUFFIXES:
        return "data"
    return "prose"


def estimate(text: str, kind: str) -> int:
    """Characters over a per-class ratio, with a floor of one token per word.

    The floor matters on files that are mostly short lines: a ratio alone
    undercounts them, because every newline and every short identifier is its
    own token no matter how few characters it holds.
    """
    if not text:
        return 0
    by_chars = len(text) / RATIOS[kind]
    by_words = len(text.split()) * 1.15
    return int(max(by_chars, by_words))


def count_exact(text: str, model: str, api_key: str) -> int:
    """Ask Anthropic what the count actually is. Free endpoint, rate limited."""
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": text}]}
    ).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())["input_tokens"]


def read(path: Path) -> str:
    # newline="" keeps CRLF intact: a Windows checkout really does carry those
    # extra bytes into the context, and translating them away would flatter the
    # count on exactly the machines that need it most.
    with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        return handle.read()


def discover(root: Path) -> list[Path]:
    """The files loaded before the first prompt, plus any skills in the project."""
    found = [root / name for name in ALWAYS_LOADED]
    found += sorted((root / ".claude" / "skills").glob("*/SKILL.md"))
    found += sorted((root / ".claude" / "agents").glob("*.md"))
    return [path for path in found if path.is_file()]


def is_always_loaded(path: Path, root: Path) -> bool:
    try:
        relative = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        relative = path.name
    return relative in ALWAYS_LOADED or path.name in ("CLAUDE.md", "CLAUDE.local.md")


def approx_symbol() -> str:
    """'~' rather than '≈' when the console cannot encode it.

    A cp1252 Windows console raises UnicodeEncodeError on the maths symbol, and
    a crash while reporting a token count is a silly way to lose the report.
    """
    encoding = getattr(sys.stdout, "encoding", None) or "ascii"
    try:
        "≈".encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return "~"
    return "≈"


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="count_tokens.py",
        description="Estimate what a file costs Claude, as a reference point.",
    )
    parser.add_argument(
        "paths", nargs="*", type=Path,
        help="Files to count. With none, finds the files loaded into every session.",
    )
    parser.add_argument(
        "--exact", action="store_true",
        help="Use Anthropic's count_tokens endpoint. Needs ANTHROPIC_API_KEY.",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Model for --exact.")
    parser.add_argument(
        "--window", type=int, default=DEFAULT_WINDOW,
        help=f"Context window to report against (default {DEFAULT_WINDOW:,}).",
    )
    parser.add_argument("--json", action="store_true", help="Machine-readable output.")
    args = parser.parse_args()

    root = Path.cwd()
    paths = args.paths or discover(root)
    if not paths:
        print(
            "Nothing to count: no CLAUDE.md, AGENTS.md or .claude/skills here.\n"
            "Pass paths explicitly, or run this from a project root.",
            file=sys.stderr,
        )
        return 1

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if args.exact and not api_key:
        print(
            "--exact needs ANTHROPIC_API_KEY; falling back to the estimate.",
            file=sys.stderr,
        )
    # One name that is either a usable key or None, so the branch below cannot
    # reach the network without one.
    measure_with = api_key if (args.exact and api_key) else None
    exact = measure_with is not None

    rows, failures = [], []
    for path in paths:
        if not path.is_file():
            failures.append((path, "not a file"))
            continue
        text = read(path)
        kind = classify(path)
        if measure_with is not None:
            try:
                tokens, measured = count_exact(text, args.model, measure_with), True
            except (urllib.error.URLError, KeyError, TimeoutError) as error:
                failures.append((path, f"count_tokens failed: {error}"))
                tokens, measured = estimate(text, kind), False
        else:
            tokens, measured = estimate(text, kind), False
        rows.append(
            {
                "path": str(path),
                "tokens": tokens,
                "measured": measured,
                "kind": kind,
                "bytes": len(text),
                "always_loaded": is_always_loaded(path, root),
                "percent_of_window": round(100 * tokens / args.window, 2),
            }
        )

    if args.json:
        print(json.dumps({"window": args.window, "files": rows}, indent=2))
        return 0 if not failures else 1

    tilde = approx_symbol()
    width = max((len(row["path"]) for row in rows), default=4)
    for row in rows:
        marker = "" if row["measured"] else f"{tilde} "
        note = "loaded every session" if row["always_loaded"] else row["kind"]
        print(
            f"  {row['path']:<{width}}  {marker}{row['tokens']:>8,} tokens"
            f"  {row['percent_of_window']:>6.2f}% of {args.window // 1000}K"
            f"   {note}"
        )

    resident = sum(row["tokens"] for row in rows if row["always_loaded"])
    if resident:
        share = 100 * resident / args.window
        low, high = resident * (1 - BAND), resident * (1 + BAND)
        print()
        print(
            f"  Always loaded: {tilde} {resident:,} tokens ({share:.1f}% of the window)"
            + ("" if exact else f", give or take ({low:,.0f}-{high:,.0f}).")
        )
        print(
            "  That is paid on every turn of every session, before you type anything."
        )

    if not exact:
        print()
        print(
            "  Estimated from character counts. There is no public Claude tokenizer;"
        )
        print(
            "  for the authoritative figure, set ANTHROPIC_API_KEY and pass --exact."
        )

    for path, reason in failures:
        print(f"  skipped {path}: {reason}", file=sys.stderr)

    print()
    print("  -- count-tokens, free and open, from claudeusagelimits.com")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
