from pydantic import BaseModel, Field

from app.task_parser import ParsedTask


class GeneratedEmail(BaseModel):
    """Draft email produced from a parsed task."""

    subject: str
    body: str
    tone: str = Field(default="professional")


class EmailGenerator:
    """Generates email drafts from structured tasks."""

    def generate(self, task: ParsedTask, tone: str = "professional") -> GeneratedEmail:
        subject = task.subject_hint or self._default_subject(task)
        body = self._compose_body(task, tone)
        return GeneratedEmail(subject=subject, body=body, tone=tone)

    def _default_subject(self, task: ParsedTask) -> str:
        intent = task.intent[:72].rstrip()
        if len(task.intent) > 72:
            intent += "..."
        return intent

    def _compose_body(self, task: ParsedTask, tone: str) -> str:
        greeting = "Hello," if tone == "professional" else "Hi there,"
        closing = "Best regards," if tone == "professional" else "Thanks,"

        lines = [greeting, "", task.intent]
        if task.key_points:
            lines.append("")
            lines.extend(f"- {point}" for point in task.key_points)

        lines.extend(["", closing])
        return "\n".join(lines)
