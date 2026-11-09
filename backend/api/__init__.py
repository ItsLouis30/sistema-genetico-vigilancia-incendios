"""API FastAPI; conserva `backend.api:app` como entrada pública."""

from .app import app

__all__ = ["app"]
