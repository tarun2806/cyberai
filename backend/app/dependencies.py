"""Shared FastAPI dependencies and application-wide runtime singletons."""
from typing import Optional

from .inference_engine import InferenceEngine

_inference_engine: Optional[InferenceEngine] = None


def get_inference_engine() -> InferenceEngine:
    """Return the application-wide InferenceEngine singleton."""
    global _inference_engine
    if _inference_engine is None:
        from .config.settings import settings

        _inference_engine = InferenceEngine(mode=settings.MODE)
    return _inference_engine


def set_inference_engine(engine: InferenceEngine) -> None:
    """Register the InferenceEngine instance (called once from main.py at startup)."""
    global _inference_engine
    _inference_engine = engine
