import logging
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints
from starlette.concurrency import run_in_threadpool

from . import embed, mcp_server, rerank
from .assistant import Answer, Assistant
from .config import ROOT
from .db import open_pool
from .ingest import ingest
from .llm import LanguageModel, ModelUnavailable
from .search import Language
from .ticket import Ticket, draft_ticket

log = logging.getLogger("kummerkasten")


class Question(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
    lang: Language


class Problem(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)]
    lang: Language


router = APIRouter(prefix="/api")


@router.get("/health")
async def health(request: Request) -> dict:
    return {"status": "ok", "model": await request.app.state.model.is_up()}


@router.post("/ask")
async def ask(question: Question, request: Request) -> Answer:
    return await request.app.state.assistant.answer(question.text, question.lang)


@router.post("/ticket")
async def ticket(problem: Problem, request: Request) -> Ticket:
    return await draft_ticket(request.app.state.model, problem.text, problem.lang)


async def model_unavailable(request: Request, error: ModelUnavailable) -> JSONResponse:
    # The question itself is never logged. It may hold private details.
    log.warning("language model failed: %s", error)
    return JSONResponse({"detail": "The language model is not available"}, 503)


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        pool = await run_in_threadpool(open_pool)
        loaded = await run_in_threadpool(ingest, pool)
        log.info("passages loaded: %s", loaded or "already there")
        # Otherwise the first question would wait for the download of these models.
        await run_in_threadpool(embed.load)
        await run_in_threadpool(rerank.load)
        model = LanguageModel()
        app.state.pool, app.state.model, app.state.assistant = pool, model, Assistant(pool, model)
        async with mcp.session_manager.run():
            yield
        await model.close()
        pool.close()

    app = FastAPI(title="Kummerkasten", lifespan=lifespan)
    app.add_exception_handler(ModelUnavailable, model_unavailable)
    app.include_router(router)
    mcp = mcp_server.build(lambda: app.state.pool)
    app.mount("/mcp", mcp.streamable_http_app())
    # The page is mounted last, because it catches every path that is left.
    if (page := ROOT / "web" / "dist").is_dir():
        app.mount("/", StaticFiles(directory=page, html=True))
    return app
