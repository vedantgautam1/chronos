"""usage_limit.py: did a failed Claude session stop at its plan's usage limit, and until when? (B04I)

The build action keeps the session's words in a file and prints only ``is_error: true``. This reads the
file and prints one line for chain.py to find in the run's log, never any of the file's own text:

    chronos-usage-limit until=<UTC time>
    chronos-model-error status=<number or none> reason=<the session's terminal_reason>

Standard library only: the workflow runs it alone, with ``python3 -I``.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

LIMIT_WAIT_HOURS = 5               # a usage limit that prints no reset time
RESET_DAYS = 8                     # a reset further off than this is not one: the longest limit is weekly
LIMIT = re.compile(r"(?:usage|session|weekly) limit", re.IGNORECASE)


def limit_until(text: str | None, now: datetime) -> datetime | None:
    """B04B: when a vendor's usage limit resets, from its message; LIMIT_WAIT_HOURS from now if
    it prints no time; None if the text is no usage limit message."""
    found = LIMIT.search(text or "")
    if not found:
        return None
    text = text[found.start():]
    epoch = re.match(r"[^\n|]{0,60}\|(\d{10})\b", text)
    if epoch:
        return datetime.fromtimestamp(int(epoch.group(1)), UTC)
    wait = re.search(r"(?:try again|resets?)\D{0,20}in\s+(\d+)\s*(minute|hour|min|h)", text, re.IGNORECASE)
    if wait:
        hours = wait.group(2).lower().startswith("h")
        return now + (timedelta(hours=int(wait.group(1))) if hours else timedelta(minutes=int(wait.group(1))))
    at = re.search(r"resets?\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*\(?UTC", text, re.IGNORECASE)
    if at and int(at.group(1)) < 24:
        hour = int(at.group(1))
        if at.group(3):
            hour = hour % 12 + (12 if at.group(3).lower() == "pm" else 0)
        when = now.astimezone(UTC).replace(hour=hour, minute=int(at.group(2) or 0), second=0, microsecond=0)
        return when if when > now else when + timedelta(days=1)
    return now + timedelta(hours=LIMIT_WAIT_HOURS)


def messages(text: str) -> list[dict]:
    """The session's messages: the action writes one JSON list; one object a line is read too."""
    try:
        found = json.loads(text)
    except ValueError:
        found = []
        for line in text.splitlines():
            try:
                found.append(json.loads(line))
            except ValueError:
                continue
    return [m for m in found if isinstance(m, dict)] if isinstance(found, list) else []


def _reset(info: dict, now: datetime) -> datetime | None:
    """``resetsAt``, read as seconds and then as milliseconds: the documentation gives no unit."""
    at = info.get("resetsAt")
    if isinstance(at, bool) or not isinstance(at, int | float):
        return None
    for seconds in (at, at / 1000):
        if now.timestamp() < seconds <= (now + timedelta(days=RESET_DAYS)).timestamp():
            return datetime.fromtimestamp(int(seconds), UTC)
    return None


def marker(text: str, now: datetime) -> str:
    """The one line for the log. An expired token also ends with no cost and no model used, so only
    the message, status 429 or a rejected rate-limit event make it a limit."""
    all_of_it = messages(text)
    last = next((m for m in reversed(all_of_it) if m.get("type") == "result"), None)
    if last is None:
        return "chronos-model-error status=none reason=no-result"
    limits = [m.get("rate_limit_info") or {} for m in all_of_it if m.get("type") == "rate_limit_event"]
    rejected = [i for i in limits if i.get("status") == "rejected"]
    said = " ".join([str(last.get("result") or ""), *map(str, last.get("errors") or [])])
    status = last.get("api_error_status")
    if last.get("is_error") and (LIMIT.search(said) or status == 429 or rejected):
        until = ((_reset(rejected[-1], now) if rejected else None) or limit_until(said, now)
                 or now + timedelta(hours=LIMIT_WAIT_HOURS))
        return f"chronos-usage-limit until={until.astimezone(UTC).replace(microsecond=0).isoformat()}"
    reason = str(last.get("terminal_reason") or last.get("subtype") or "")
    return (f"chronos-model-error status={status if type(status) is int else 'none'} "
            f"reason={reason if re.fullmatch(r'[a-z_]{1,40}', reason) else 'unknown'}")


def main(argv: list[str]) -> int:
    try:
        text = Path(argv[0]).read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    print(marker(text, datetime.now(UTC)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
