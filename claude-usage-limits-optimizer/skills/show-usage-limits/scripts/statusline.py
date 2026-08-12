#!/usr/bin/env python3
"""A Claude Code status line that shows how much of your usage limit is gone.

Claude Code hands the status line a JSON payload on stdin before each render.
Two of its fields are the ones nobody sees anywhere else without opening a menu:

    rate_limits.five_hour.used_percentage   the rolling 5-hour window
    rate_limits.seven_day.used_percentage   the weekly window

Those are the limits people actually hit. Putting them at the bottom of the
terminal turns "I ran out with no warning" into something you watched happen.

Renders as, with everything present:

    Opus  ###-------  28%   5h 23% (2h11m)   wk 41%   $0.55

Every field is optional and every one degrades to nothing rather than to a
wrong number - see the notes at each accessor for when each one is absent.

Zero dependencies. Python 3.8+. Reads stdin, writes one line, exits 0 always:
a status line that crashes takes the status bar down with it, and no reading of
your rate limits is worth that.
"""

from __future__ import annotations

import json
import sys
import time

BAR_WIDTH = 10

# ANSI, used only when the stream is a terminal that admits to being one.
RESET = "\033[0m"
DIM = "\033[2m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"

# Thresholds are deliberately early. By the time a window is 90% spent the
# warning is useless: you cannot un-spend it. 60% is roughly the point where
# choosing a cheaper model, or clearing a stale session, still changes the
# outcome for the rest of the window.
WARN_AT = 60
DANGER_AT = 85


def safe_glyphs() -> tuple[str, str]:
    """Block characters, or ASCII where the console cannot encode them.

    A cp1252 Windows console raises UnicodeEncodeError on the block glyphs, and
    the whole status line disappears. ASCII everywhere it might.
    """
    encoding = getattr(sys.stdout, "encoding", None) or "ascii"
    try:
        "▓░".encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return "#", "-"
    return "▓", "░"


def colour(percent: float, text: str, enabled: bool) -> str:
    if not enabled:
        return text
    if percent >= DANGER_AT:
        return f"{RED}{text}{RESET}"
    if percent >= WARN_AT:
        return f"{YELLOW}{text}{RESET}"
    return f"{GREEN}{text}{RESET}"


def bar(percent: float, filled_glyph: str, empty_glyph: str) -> str:
    filled = int(percent * BAR_WIDTH / 100)
    filled = max(0, min(BAR_WIDTH, filled))
    return filled_glyph * filled + empty_glyph * (BAR_WIDTH - filled)


def until(timestamp: float | None) -> str:
    """'2h11m' until a reset, or '' when the reset time is absent or past.

    The weekly window resets days out, and '83h19m' is a number you have to do
    arithmetic on before it means anything, so past two days this switches to
    days and hours.
    """
    if not timestamp:
        return ""
    seconds = int(timestamp - time.time())
    if seconds <= 0:
        return ""
    minutes_total = seconds // 60
    hours, minutes = divmod(minutes_total, 60)
    if hours >= 48:
        days, hours = divmod(hours, 24)
        return f"{days}d{hours}h"
    return f"{hours}h{minutes:02d}m" if hours else f"{minutes}m"


def window(data: dict, key: str, label: str, enabled: bool) -> str:
    """One rate-limit window, or '' when this account does not report it.

    `rate_limits` is present only for Claude.ai subscribers (Pro and Max), and
    only after the session's first API response. Each window can be absent
    independently of the other, so neither is inferred from the other.
    """
    limits = data.get("rate_limits") or {}
    entry = limits.get(key) or {}
    percent = entry.get("used_percentage")
    if percent is None:
        return ""
    remaining = until(entry.get("resets_at"))
    text = f"{label} {percent:.0f}%"
    if remaining:
        text += f" ({remaining})"
    return colour(percent, text, enabled)


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0

    enabled = sys.stdout.isatty()
    filled_glyph, empty_glyph = safe_glyphs()
    parts: list[str] = []

    model = (data.get("model") or {}).get("display_name")
    if model:
        parts.append(model)

    # used_percentage is null before the first API call of a session, and again
    # after /compact until the next one repopulates it. Absent, not zero.
    context = data.get("context_window") or {}
    percent = context.get("used_percentage")
    if percent is not None:
        size = context.get("context_window_size") or 200_000
        parts.append(
            colour(percent, bar(percent, filled_glyph, empty_glyph), enabled)
            + f" {percent:>3.0f}%"
            + (f" of {size // 1000}K" if size != 200_000 else "")
        )

    for key, label in (("five_hour", "5h"), ("seven_day", "wk")):
        rendered = window(data, key, label, enabled)
        if rendered:
            parts.append(rendered)

    cost = (data.get("cost") or {}).get("total_cost_usd")
    if cost:
        text = f"${cost:.2f}"
        parts.append(f"{DIM}{text}{RESET}" if enabled else text)

    if parts:
        print("  ".join(parts))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        # Never take the status bar down. A missing line is a nuisance; a
        # traceback rendered into the status bar on every keystroke is not.
        sys.exit(0)
