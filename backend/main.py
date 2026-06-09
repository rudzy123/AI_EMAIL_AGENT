from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field, field_validator

from backend.email_generator import generate_email
from backend.gmail_client import (
    GmailAuthenticationError,
    GmailSendError,
    send_email as gmail_send_email,
)
from backend.task_parser import ParsedTask, parse_task

app = FastAPI(
    title="AI Email Agent",
    description="Automated email task parsing and draft generation",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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


class SendEmailRequest(BaseModel):
    to: EmailStr
    subject: str = Field(..., min_length=1, max_length=998)
    body: str = Field(..., min_length=1, max_length=100_000)

    @field_validator("subject", "body", mode="before")
    @classmethod
    def strip_and_validate_content(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Must be a string.")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Must not be empty.")
        if "\x00" in cleaned:
            raise ValueError("Invalid characters in input.")
        return cleaned


class SendEmailResponse(BaseModel):
    success: bool
    message_id: str | None = None
    thread_id: str | None = None
    detail: str | None = None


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


@app.post("/send-email", response_model=SendEmailResponse)
def send_email(request: SendEmailRequest) -> SendEmailResponse:
    try:
        result = gmail_send_email(
            to=str(request.to),
            subject=request.subject,
            body=request.body,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GmailAuthenticationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except GmailSendError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return SendEmailResponse(
        success=True,
        message_id=result["message_id"],
        thread_id=result["thread_id"],
        detail="Email sent successfully.",
    )
