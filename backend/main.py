from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.email_generator import generate_email
from backend.task_parser import ParsedTask, parse_task

app = FastAPI(
    title="AI Email Agent",
    description="Automated email task parsing and draft generation",
    version="0.1.0",
)


class TaskRequest(BaseModel):
    input: str = Field(min_length=1, description="Natural-language task description")
    tone: Literal["formal", "friendly"] = Field(
        default="formal",
        description="Tone for generated email drafts",
    )


class EmailDraft(BaseModel):
    subject: str
    body: str


class TaskResponse(BaseModel):
    task: ParsedTask
    email_draft: EmailDraft | None = None
    requires_confirmation: bool


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/task", response_model=TaskResponse)
def process_task(request: TaskRequest) -> TaskResponse:
    try:
        parsed = parse_task(request.input)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    email_draft: EmailDraft | None = None
    requires_confirmation = False

    if parsed["email_intent"]:
        draft = generate_email(request.input, tone=request.tone)
        email_draft = EmailDraft(subject=draft["subject"], body=draft["body"])
        requires_confirmation = True

    return TaskResponse(
        task=parsed,
        email_draft=email_draft,
        requires_confirmation=requires_confirmation,
    )
