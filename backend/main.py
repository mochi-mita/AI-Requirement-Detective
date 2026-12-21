"""FastAPI application entry point for AI Requirement Detective."""

from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator

from analyzer import analyze

# Load environment variables from the repository root .env file.
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
MODEL_NAME = os.getenv("MODEL_NAME", "MoritzLaurer/deberta-v3-base-zeroshot-v2.0")

logger = logging.getLogger(__name__)


def load_classifier(model_name: str) -> Any:
    """Load the Hugging Face zero-shot classification pipeline on CPU."""
    from transformers import pipeline

    return pipeline(
        "zero-shot-classification",
        model=model_name,
        device=-1,
    )


class AnalyzeRequest(BaseModel):
    """Request payload for POST /api/analyze."""

    description: str

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        """Trim whitespace and enforce 20..5000 character bounds."""
        trimmed = value.strip()
        if len(trimmed) < 20 or len(trimmed) > 5000:
            raise ValueError(
                "Description must be between 20 and 5000 characters after trimming."
            )
        return trimmed


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the zero-shot classification pipeline once at startup."""
    app.state.classifier = None
    app.state.model_loaded = False
    try:
        app.state.classifier = load_classifier(MODEL_NAME)
        app.state.model_loaded = True
    except Exception as exc:
        logger.warning(
            "Zero-shot model '%s' failed to load (%s). Health will report model_loaded=false.",
            MODEL_NAME,
            type(exc).__name__,
        )
        app.state.classifier = None
        app.state.model_loaded = False

    yield

    app.state.classifier = None
    app.state.model_loaded = False


app = FastAPI(
    title="AI Requirement Detective",
    description="Analyzes software project descriptions for gaps, ambiguities, and hidden requirements.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return a generic JSON error response for unexpected server errors."""
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )


@app.get("/api/health")
def health_check(request: Request) -> dict[str, object]:
    """Return server health and model load status."""
    model_loaded = bool(getattr(request.app.state, "model_loaded", False))
    return {
        "status": "ok",
        "model_loaded": model_loaded,
    }


@app.post("/api/analyze")
def analyze_description(payload: AnalyzeRequest, request: Request) -> dict[str, Any]:
    """Analyze a software project description using the loaded classifier."""
    classifier = getattr(request.app.state, "classifier", None)
    model_loaded = bool(getattr(request.app.state, "model_loaded", False))

    if not model_loaded or classifier is None:
        raise HTTPException(
            status_code=503,
            detail="Analysis model is currently unavailable.",
        )

    return analyze(payload.description, classifier)
