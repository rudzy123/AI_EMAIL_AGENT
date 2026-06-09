"""FastAPI entry point — re-exports the backend application."""

from backend.main import app

__all__ = ["app"]
