from dataclasses import dataclass
from pathlib import Path

from app.email_generator import GeneratedEmail


@dataclass
class GmailSendResult:
    message_id: str
    thread_id: str | None = None


class GmailClient:
    """Thin wrapper around the Gmail API for sending drafts."""

    def __init__(
        self,
        credentials_path: Path | str = "credentials.json",
        token_path: Path | str = "token.json",
    ) -> None:
        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path)
        self._service = None

    def connect(self) -> None:
        """Authenticate with Gmail using OAuth credentials."""
        if not self.credentials_path.exists():
            raise FileNotFoundError(
                f"Gmail credentials not found at {self.credentials_path}. "
                "Download OAuth client credentials from Google Cloud Console."
            )
        # OAuth flow and service construction will be implemented when credentials are configured.
        self._service = None

    def send(self, to: str, email: GeneratedEmail) -> GmailSendResult:
        """Send an email via Gmail."""
        if self._service is None:
            raise RuntimeError("Gmail client is not connected. Call connect() first.")

        raise NotImplementedError("Gmail send is not yet implemented.")
