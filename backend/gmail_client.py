"""Gmail API client with OAuth2 authentication."""

from __future__ import annotations

import base64
import os
import re
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, TypedDict

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

GMAIL_SEND_SCOPE = "https://www.googleapis.com/auth/gmail.send"
SCOPES = [GMAIL_SEND_SCOPE]

DEFAULT_CREDENTIALS_PATH = Path(
    os.getenv("GMAIL_CREDENTIALS_PATH", "credentials.json")
)
DEFAULT_TOKEN_PATH = Path(os.getenv("GMAIL_TOKEN_PATH", "token.json"))

EMAIL_ADDRESS_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class GmailSendResult(TypedDict):
    message_id: str
    thread_id: str | None


class GmailClientError(Exception):
    """Base error for Gmail client operations."""


class GmailAuthenticationError(GmailClientError):
    """Raised when OAuth credentials cannot be loaded or refreshed."""


class GmailSendError(GmailClientError):
    """Raised when the Gmail API rejects a send request."""


class GmailClient:
    """Send emails through the Gmail API using OAuth2."""

    def __init__(
        self,
        credentials_path: Path | str | None = None,
        token_path: Path | str | None = None,
    ) -> None:
        self.credentials_path = Path(credentials_path or DEFAULT_CREDENTIALS_PATH)
        self.token_path = Path(token_path or DEFAULT_TOKEN_PATH)
        self._service: Any | None = None

    def authenticate(self) -> None:
        """Load or refresh OAuth credentials and initialize the Gmail service."""
        creds = self._load_credentials()
        try:
            self._service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        except Exception as exc:
            raise GmailAuthenticationError(
                "Failed to initialize Gmail API client."
            ) from exc

    def send_email(self, to: str, subject: str, body: str) -> GmailSendResult:
        """Send a plain-text email to the given recipient."""
        recipient = to.strip()
        if not recipient:
            raise ValueError("Recipient address cannot be empty.")
        if not EMAIL_ADDRESS_PATTERN.match(recipient):
            raise ValueError(f"Invalid recipient email address: {to}")
        if not subject.strip():
            raise ValueError("Email subject cannot be empty.")
        if not body.strip():
            raise ValueError("Email body cannot be empty.")

        if self._service is None:
            self.authenticate()

        message = self._build_message(recipient, subject.strip(), body)
        try:
            response = (
                self._service.users()
                .messages()
                .send(userId="me", body=message)
                .execute()
            )
        except HttpError as exc:
            status = getattr(exc, "status_code", None) or getattr(exc.resp, "status", "unknown")
            raise GmailSendError(
                f"Gmail API send failed with status {status}."
            ) from exc
        except Exception as exc:
            raise GmailSendError("Unexpected error while sending email.") from exc

        return {
            "message_id": response.get("id", ""),
            "thread_id": response.get("threadId"),
        }

    def _load_credentials(self) -> Credentials:
        creds: Credentials | None = None

        if self.token_path.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)
            except (OSError, ValueError) as exc:
                raise GmailAuthenticationError(
                    f"Unable to read OAuth token file at {self.token_path}."
                ) from exc

        if creds and creds.valid:
            return creds

        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as exc:
                raise GmailAuthenticationError(
                    "OAuth token refresh failed. Re-authenticate with your credentials file."
                ) from exc
            self._save_token(creds)
            return creds

        if not self.credentials_path.exists():
            raise GmailAuthenticationError(
                f"Gmail OAuth credentials not found at {self.credentials_path}. "
                "Download OAuth client credentials from Google Cloud Console and "
                "set GMAIL_CREDENTIALS_PATH if stored elsewhere."
            )

        try:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(self.credentials_path),
                SCOPES,
            )
            creds = flow.run_local_server(port=0)
        except (OSError, ValueError) as exc:
            raise GmailAuthenticationError(
                f"Unable to complete OAuth flow using {self.credentials_path}."
            ) from exc
        except Exception as exc:
            raise GmailAuthenticationError("OAuth authorization failed.") from exc

        self._save_token(creds)
        return creds

    def _save_token(self, creds: Credentials) -> None:
        try:
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            self.token_path.write_text(creds.to_json(), encoding="utf-8")
        except OSError as exc:
            raise GmailAuthenticationError(
                f"Unable to save OAuth token to {self.token_path}."
            ) from exc

    @staticmethod
    def _build_message(to: str, subject: str, body: str) -> dict[str, str]:
        mime_message = MIMEText(body, "plain", "utf-8")
        mime_message["To"] = to
        mime_message["Subject"] = subject
        encoded = base64.urlsafe_b64encode(mime_message.as_bytes()).decode("utf-8")
        return {"raw": encoded}


_default_client: GmailClient | None = None


def send_email(
    to: str,
    subject: str,
    body: str,
    *,
    credentials_path: Path | str | None = None,
    token_path: Path | str | None = None,
) -> GmailSendResult:
    """Send an email using the Gmail API with OAuth2 authentication."""
    global _default_client

    if credentials_path is not None or token_path is not None:
        client = GmailClient(
            credentials_path=credentials_path,
            token_path=token_path,
        )
        return client.send_email(to, subject, body)

    if _default_client is None:
        _default_client = GmailClient()

    return _default_client.send_email(to, subject, body)
