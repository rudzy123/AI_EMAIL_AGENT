from pydantic import BaseModel, Field


class ParsedTask(BaseModel):
    """Structured representation of a natural-language email task."""

    intent: str = Field(description="Primary goal of the email")
    recipient_hint: str | None = Field(default=None, description="Inferred recipient if mentioned")
    subject_hint: str | None = Field(default=None, description="Suggested subject line")
    key_points: list[str] = Field(default_factory=list, description="Bullet points to include")
    raw_input: str = Field(description="Original user input")


class TaskParser:
    """Parses natural-language instructions into structured email tasks."""

    def parse(self, raw_input: str) -> ParsedTask:
        text = raw_input.strip()
        if not text:
            raise ValueError("Task input cannot be empty")

        return ParsedTask(
            intent=text,
            recipient_hint=self._extract_recipient(text),
            subject_hint=self._extract_subject(text),
            key_points=self._extract_key_points(text),
            raw_input=text,
        )

    def _extract_recipient(self, text: str) -> str | None:
        lowered = text.lower()
        for marker in ("to ", "email "):
            if marker in lowered:
                idx = lowered.index(marker) + len(marker)
                fragment = text[idx:].split(",")[0].split(".")[0].strip()
                if fragment:
                    return fragment
        return None

    def _extract_subject(self, text: str) -> str | None:
        lowered = text.lower()
        for marker in ("subject:", "subject "):
            if marker in lowered:
                idx = lowered.index(marker) + len(marker)
                return text[idx:].split(".")[0].strip() or None
        return None

    def _extract_key_points(self, text: str) -> list[str]:
        sentences = [s.strip() for s in text.replace(";", ".").split(".") if s.strip()]
        if len(sentences) <= 1:
            return []
        return sentences[1:]
