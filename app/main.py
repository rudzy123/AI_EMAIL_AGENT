from fastapi import FastAPI

from app.email_generator import EmailGenerator
from app.task_parser import TaskParser

app = FastAPI(
    title="AI Email Agent",
    description="Automated email task parsing and generation",
    version="0.1.0",
)

task_parser = TaskParser()
email_generator = EmailGenerator()


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/parse-task")
def parse_task(raw_input: str) -> dict:
    task = task_parser.parse(raw_input)
    return task.model_dump()


@app.post("/generate-email")
def generate_email(task_description: str, tone: str = "professional") -> dict[str, str]:
    task = task_parser.parse(task_description)
    email = email_generator.generate(task, tone=tone)
    return email.model_dump()
