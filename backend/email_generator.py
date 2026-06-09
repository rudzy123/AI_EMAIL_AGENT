import re
from datetime import date
from typing import Literal, TypedDict

from backend.task_parser import ParsedTask, parse_task

Tone = Literal["formal", "friendly"]


class GeneratedEmail(TypedDict):
    subject: str
    body: str


REMIND_PATTERN = re.compile(
    r"\bremind\s+(?P<recipient>[A-Z][a-z]+)\s+to\s+(?P<action>.+?)(?:[.!?]|$)",
    re.IGNORECASE,
)
EMAIL_TO_PATTERN = re.compile(
    r"\b(?:email|mail|message|notify|tell|ask)\s+(?P<recipient>[A-Z][a-z]+)\s+"
    r"(?:to\s+)?(?P<action>.+?)(?:[.!?]|$)",
    re.IGNORECASE,
)
FOLLOW_UP_PATTERN = re.compile(r"\bfollow[\s-]?up\b", re.IGNORECASE)
REQUEST_PATTERN = re.compile(r"\b(?:please|request|need you to|can you)\b", re.IGNORECASE)
DEADLINE_SUFFIX_PATTERN = re.compile(
    r"\s+(?:by|on|before)\s+"
    r"(?:tomorrow|today|next week|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    r"(?:,\s+[A-Za-z]+\s+\d{1,2},\s+\d{4})?)\s*$",
    re.IGNORECASE,
)

TEMPLATES: dict[Tone, dict[str, str]] = {
    "formal": {
        "greeting_named": "Dear {recipient},",
        "greeting_generic": "Hello,",
        "intro": "I hope this message finds you well.",
        "reminder": "This is a reminder to {action}.",
        "request": "I am writing to request that you {action}.",
        "follow_up": "I am following up regarding {action}.",
        "general": "I am writing regarding {action}.",
        "deadline": "Please complete this by {deadline}.",
        "closing": "Best regards,",
    },
    "friendly": {
        "greeting_named": "Hi {recipient},",
        "greeting_generic": "Hi there,",
        "intro": "Hope you're doing well.",
        "reminder": "Just a quick reminder to {action}.",
        "request": "Could you please {action}?",
        "follow_up": "Following up on {action}.",
        "general": "Wanted to reach out about {action}.",
        "deadline": "If possible, please get this done by {deadline}.",
        "closing": "Thanks,",
    },
}


def _extract_recipient_and_action(task: str) -> tuple[str | None, str | None, str | None]:
    for pattern in (REMIND_PATTERN, EMAIL_TO_PATTERN):
        match = pattern.search(task)
        if match:
            return match.group("recipient").title(), match.group("action").strip(), "reminder"
    return None, None, None


def _normalize_action(action: str) -> str:
    cleaned = action.strip().rstrip(".")
    cleaned = re.sub(r"^(?:to\s+)", "", cleaned, flags=re.IGNORECASE)
    cleaned = DEADLINE_SUFFIX_PATTERN.sub("", cleaned).strip()
    return cleaned


def _action_to_subject_phrase(action: str) -> str:
    normalized = _normalize_action(action)

    verb_noun_patterns = (
        (r"^submit(?:ting)?\s+(?:the\s+)?(.+)$", "Submission"),
        (r"^complete(?:ting)?\s+(?:the\s+)?(.+)$", "Completion"),
        (r"^send(?:ing)?\s+(?:the\s+)?(.+)$", "Delivery"),
        (r"^review(?:ing)?\s+(?:the\s+)?(.+)$", "Review"),
        (r"^prepare(?:ing)?\s+(?:the\s+)?(.+)$", "Preparation"),
    )
    for pattern, suffix in verb_noun_patterns:
        match = re.match(pattern, normalized, re.IGNORECASE)
        if match:
            topic = match.group(1).strip()
            return f"{topic.title()} {suffix}"

    words = normalized.split()
    if not words:
        return "Requested Action"
    if len(words) == 1:
        return words[0].capitalize()
    return normalized.title()


def _format_deadline_safe(due_date: str | None, raw_input: str) -> str | None:
    if not due_date:
        return None
    try:
        weekday_match = re.search(
            r"\b(?:by|on|before)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
            raw_input,
            re.IGNORECASE,
        )
        if weekday_match:
            return weekday_match.group(1).capitalize()
        if re.search(r"\btomorrow\b", raw_input, re.IGNORECASE):
            return "tomorrow"
        if re.search(r"\btoday\b", raw_input, re.IGNORECASE):
            return "today"
        if re.search(r"\bnext week\b", raw_input, re.IGNORECASE):
            return "next week"
        parsed_date = date.fromisoformat(due_date)
        return parsed_date.strftime("%A, %B %d, %Y")
    except ValueError:
        return due_date


def _detect_message_kind(task: str, explicit_kind: str | None) -> str:
    if explicit_kind == "reminder":
        return "reminder"
    if FOLLOW_UP_PATTERN.search(task):
        return "follow_up"
    if REQUEST_PATTERN.search(task):
        return "request"
    if re.search(r"\bremind\b", task, re.IGNORECASE):
        return "reminder"
    return "general"


def _build_subject(
    parsed: ParsedTask,
    raw_input: str,
    recipient: str | None,
    action: str | None,
    message_kind: str,
) -> str:
    deadline = _format_deadline_safe(parsed["due_date"], raw_input)
    deadline_suffix = f" by {deadline}" if deadline else ""

    if message_kind == "reminder" and action:
        topic = _action_to_subject_phrase(action)
        return f"Reminder: {topic}{deadline_suffix}"

    if recipient and action:
        topic = _action_to_subject_phrase(action)
        return f"{topic}{deadline_suffix}"

    task_subject = parsed["task"].rstrip(".")
    if len(task_subject) > 72:
        task_subject = task_subject[:72].rstrip() + "..."
    if deadline and "by " not in task_subject.lower():
        return f"{task_subject}{deadline_suffix}"
    return task_subject


def _build_body(
    parsed: ParsedTask,
    raw_input: str,
    tone: Tone,
    recipient: str | None,
    action: str | None,
    message_kind: str,
) -> str:
    template = TEMPLATES[tone]
    greeting = (
        template["greeting_named"].format(recipient=recipient)
        if recipient
        else template["greeting_generic"]
    )

    action_text = _normalize_action(action or parsed["task"])
    action_text = action_text[0].lower() + action_text[1:] if action_text else parsed["task"].lower()

    core = template[message_kind].format(action=action_text)
    deadline = _format_deadline_safe(parsed["due_date"], raw_input)

    lines = [greeting, "", template["intro"], "", core]
    if deadline:
        lines.extend(["", template["deadline"].format(deadline=deadline)])
    lines.extend(["", template["closing"]])
    return "\n".join(lines)


def generate_email(
    task_input: str,
    tone: Tone = "formal",
    reference: date | None = None,
) -> GeneratedEmail:
    """Generate a professional email draft from natural-language task input."""
    text = task_input.strip()
    if not text:
        raise ValueError("Task input cannot be empty")
    if tone not in TEMPLATES:
        raise ValueError(f"Unsupported tone: {tone}. Use 'formal' or 'friendly'.")

    parsed = parse_task(text, reference=reference)
    recipient, action, explicit_kind = _extract_recipient_and_action(parsed["task"])
    message_kind = _detect_message_kind(parsed["task"], explicit_kind)

    return {
        "subject": _build_subject(parsed, text, recipient, action, message_kind),
        "body": _build_body(parsed, text, tone, recipient, action, message_kind),
    }


class EmailGenerator:
    """Generates email drafts from natural-language task input."""

    def __init__(self, tone: Tone = "formal", reference: date | None = None) -> None:
        self.tone = tone
        self.reference = reference

    def generate(self, task_input: str, tone: Tone | None = None) -> GeneratedEmail:
        return generate_email(
            task_input,
            tone=tone or self.tone,
            reference=self.reference,
        )
