#!/usr/bin/env python3
"""Suggest sharpening the session's first request, when it is genuinely vague.

The expensive failure mode in Claude Code is not a long prompt - it is a broad
one. "Improve this codebase" triggers wide scanning and often work that gets
thrown away, and thrown-away work is billed at output rates. A request that
names a file and a symptom does not.

So this hook fires at most once per session, and only when the first request
names nothing concrete. It never rewrites what the user typed: it adds a note
Claude can act on or ignore. Rewriting someone's words on their behalf is a
worse trade than the tokens it might save.

Reads the UserPromptSubmit payload on stdin. Exits 0 always - a hook that fails
must not stand between the user and their prompt.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

STATE_DIR = Path.home() / ".claude" / "usage-limits-optimizer"
STATE_TTL_SECONDS = 7 * 24 * 60 * 60

# Verbs that describe a direction rather than a destination. Each one is fine in
# a request that also says where; alone, each one is an invitation to scan.
BROAD_VERBS = re.compile(
    r"\b("
    r"improve|optimi[sz]e|clean(\s*up)?|refactor|moderni[sz]e|tidy|polish|"
    r"review|audit|analy[sz]e|assess|"
    r"fix(\s+the)?\s+(bugs?|issues?|problems?|errors?)|"
    r"make\s+(it|this|the\s+code)\s+\w+|"
    r"add\s+tests?|write\s+tests?|increase\s+coverage|"
    r"speed\s*(it|this)?\s*up|make\s+.*faster|"
    r"harden|secure|document|refactor"
    r")\b",
    re.IGNORECASE,
)

# Anything that pins the request to a place in the world. One of these and the
# request is concrete enough that a reformulation would add nothing.
CONCRETE = (
    re.compile(r"[\w./-]+\.(py|pyi|js|mjs|cjs|jsx|ts|tsx|go|rs|rb|java|kt|c|h|"
               r"cpp|cs|php|swift|sql|sh|ps1|md|json|ya?ml|toml|html|css|scss)\b"),
    re.compile(r"[\w-]+/[\w./-]+"),          # a path
    re.compile(r"`[^`]+`"),                   # a backticked identifier
    re.compile(r"\bline\s+\d+", re.IGNORECASE),
    re.compile(r"\b\w+\(\)"),                 # a function call
    re.compile(r"\b(error|exception|traceback|failed|failing)\b", re.IGNORECASE),
    # Named exception types, which is how most concrete bug reports arrive.
    # `\berror\b` does not match "TypeError" - the word boundary fails against
    # the preceding lowercase letter - so the prompts most worth leaving alone
    # were exactly the ones being flagged.
    re.compile(r"\b\w*(Error|Exception|Warning|Fault)\b"),
    re.compile(r"[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*"),  # a.b symbol
)

NOTE = (
    "The usage-limits-optimizer plugin noticed this is the session's first "
    "request and that it names no concrete target: no file, path, symbol, or "
    "error text. Broad requests are the expensive failure mode in Claude Code - "
    "they trigger wide scanning, and work done down the wrong path is billed at "
    "output rates and then thrown away.\n\n"
    "Before starting, consider either invoking the `optimize-prompt` skill to "
    "turn this into a specific brief, or simply asking the two or three "
    "questions that would make the target concrete. If the request is already "
    "clear enough to act on, ignore this note and proceed - it is a heuristic, "
    "not a judgement about this particular request."
)


def already_seen(session_id: str) -> bool:
    """One note per session. Also prunes stale markers while it is here."""
    if not session_id:
        return True
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        cutoff = time.time() - STATE_TTL_SECONDS
        for stale in STATE_DIR.glob("*.seen"):
            try:
                if stale.stat().st_mtime < cutoff:
                    stale.unlink()
            except OSError:
                pass
        marker = STATE_DIR / f"{re.sub(r'[^A-Za-z0-9_-]', '', session_id)}.seen"
        if marker.exists():
            return True
        marker.touch()
        return False
    except OSError:
        # No state directory means no way to avoid repeating ourselves, and a
        # note on every prompt would be worse than none at all.
        return True


def is_vague(prompt: str) -> bool:
    text = prompt.strip()
    if not text or text.startswith("/") or text.startswith("!"):
        return False
    if len(text.split()) > 30:
        # A request this long is carrying its own detail even when it names no
        # path, and a note telling its author to be more specific reads as an
        # insult rather than a help.
        return False
    if any(pattern.search(text) for pattern in CONCRETE):
        return False
    return bool(BROAD_VERBS.search(text))


def main() -> int:
    if os.environ.get("CULP_OPTIMIZER_DISABLE_PROMPT_HINT"):
        return 0
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(payload, dict):
        return 0

    # Plugin hooks also run inside subagents. A subagent's brief is written by
    # Claude, not by the user, and it is not the first prompt of anything.
    if payload.get("agent_id") or payload.get("agent_type"):
        return 0

    prompt = payload.get("user_prompt") or ""
    if not is_vague(prompt):
        return 0
    if already_seen(payload.get("session_id") or ""):
        return 0

    # additionalContext is a top-level field on this event, not a member of
    # hookSpecificOutput - putting it there is accepted and silently ignored.
    print(json.dumps({"additionalContext": NOTE}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
