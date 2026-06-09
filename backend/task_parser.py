import re
from datetime import date, timedelta
from typing import TypedDict


class ParsedTask(TypedDict):
    task: str
    due_date: str | None
    email_intent: bool


WEEKDAYS: dict[str, int] = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}

EMAIL_INTENT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(?:send|write|draft|compose|forward|reply to|respond to)\s+"
        r"(?:an?\s+)?(?:e-?mail|mail)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bemail\s+(?:to|about|regarding|the|my|a|an)\b", re.IGNORECASE),
    re.compile(r"\b(?:e-?mail)\s+(?:john|team|client|manager|boss|hr)\b", re.IGNORECASE),
    re.compile(r"\boutlook\b|\bgmail\b", re.IGNORECASE),
    re.compile(r"\b(?:cc|bcc)\b", re.IGNORECASE),
    re.compile(r"\b(?:e-?mail)\b", re.IGNORECASE),
)

DUE_DATE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bby\s+tomorrow\b", re.IGNORECASE), "tomorrow"),
    (re.compile(r"\bon\s+tomorrow\b", re.IGNORECASE), "tomorrow"),
    (re.compile(r"\btomorrow\b", re.IGNORECASE), "tomorrow"),
    (re.compile(r"\btoday\b", re.IGNORECASE), "today"),
    (re.compile(r"\bnext\s+week\b", re.IGNORECASE), "next_week"),
    (re.compile(r"\bthis\s+week\b", re.IGNORECASE), "this_week"),
    (
        re.compile(
            r"\bby\s+(?:the\s+)?end\s+of\s+(?:the\s+)?week\b",
            re.IGNORECASE,
        ),
        "end_of_week",
    ),
    (
        re.compile(
            r"\bin\s+(\d+)\s+days?\b",
            re.IGNORECASE,
        ),
        "in_days",
    ),
    (
        re.compile(
            r"\b(?:by|on|before)\s+"
            r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
            re.IGNORECASE,
        ),
        "weekday",
    ),
    (
        re.compile(
            r"\bnext\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
            re.IGNORECASE,
        ),
        "next_weekday",
    ),
)


def _weekday_on_or_after(reference: date, weekday: int) -> date:
    offset = (weekday - reference.weekday()) % 7
    return reference + timedelta(days=offset)


def _weekday_in_next_calendar_week(reference: date, weekday: int) -> date:
    days_until_next_monday = 7 - reference.weekday()
    next_week_monday = reference + timedelta(days=days_until_next_monday)
    return next_week_monday + timedelta(days=weekday)


def _resolve_due_date(reference: date, kind: str, match: re.Match[str]) -> date:
    if kind == "today":
        return reference
    if kind == "tomorrow":
        return reference + timedelta(days=1)
    if kind == "next_week":
        return reference + timedelta(days=7)
    if kind == "this_week":
        return _weekday_on_or_after(reference, 4)  # Friday
    if kind == "end_of_week":
        return _weekday_on_or_after(reference, 4)  # Friday
    if kind == "in_days":
        return reference + timedelta(days=int(match.group(1)))
    if kind == "weekday":
        weekday_name = match.group(1).lower()
        return _weekday_on_or_after(reference, WEEKDAYS[weekday_name])
    if kind == "next_weekday":
        weekday_name = match.group(1).lower()
        return _weekday_in_next_calendar_week(reference, WEEKDAYS[weekday_name])
    raise ValueError(f"Unknown due date kind: {kind}")


def _detect_due_date(text: str, reference: date | None = None) -> tuple[str | None, re.Match[str] | None]:
    reference = reference or date.today()

    for pattern, kind in DUE_DATE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        due = _resolve_due_date(reference, kind, match)
        return due.isoformat(), match

    return None, None


def _detect_email_intent(text: str) -> bool:
    return any(pattern.search(text) for pattern in EMAIL_INTENT_PATTERNS)


def _clean_task(text: str, due_date_match: re.Match[str] | None) -> str:
    cleaned = text.strip()
    if due_date_match:
        cleaned = (cleaned[: due_date_match.start()] + cleaned[due_date_match.end() :]).strip()
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = re.sub(r"^[,\-–—]+\s*|\s*[,\-–—]+$", "", cleaned)
    return cleaned or text.strip()


def parse_task(raw_input: str, reference: date | None = None) -> ParsedTask:
    """Parse a natural-language task into structured fields."""
    text = raw_input.strip()
    if not text:
        raise ValueError("Task input cannot be empty")

    due_date, due_match = _detect_due_date(text, reference=reference)
    return {
        "task": _clean_task(text, due_match),
        "due_date": due_date,
        "email_intent": _detect_email_intent(text),
    }


class TaskParser:
    """Parses natural-language instructions into structured task fields."""

    def __init__(self, reference: date | None = None) -> None:
        self.reference = reference

    def parse(self, raw_input: str) -> ParsedTask:
        return parse_task(raw_input, reference=self.reference)
