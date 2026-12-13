"""HTTP API.

Usage: uvicorn app.api.main:app
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.generation import answer
from app.generation.llm import LLMError


class AskRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    question: str = Field(min_length=3, max_length=500)


class Citation(BaseModel):
    doc: str
    quote: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    grounded: bool
    trace_id: str


def create_app(make_service=None) -> FastAPI:
    """`make_service` lets tests pass a fake instead of loading models."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if make_service:
            app.state.service = make_service()
        else:
            from app.api.service import RagService  # loads models, so import late

            app.state.service = RagService()
        yield
        getattr(app.state.service, "close", lambda: None)()

    logging.basicConfig(format="%(message)s")
    answer.logger.setLevel(logging.INFO)
    app = FastAPI(title="Hybrid RAG", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/ask", response_model=AskResponse)
    def ask(body: AskRequest, request: Request):
        try:
            return request.app.state.service.ask(body.question)
        except LLMError as error:
            logging.getLogger(__name__).error("%s", error)
            raise HTTPException(status_code=503, detail="The language model is not available.") from None

    return app


app = create_app()
