"""API web de RecetIA (FastAPI). Ver specs/api.md."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.agents.orchestrator import DomainError, Orchestrator
from app.config import Settings, get_settings
from app.kb_client import KnowledgeClient, LocalKnowledgeClient, MCPKnowledgeClient
from app.llm import LLM, build_llm
from app.models import ChatRequest, ChatResponse, SessionView, SuggestRequest, SuggestResponse
from app.storage import Storage

log = logging.getLogger("recetia")
STATIC_DIR = Path(__file__).parent / "static"


def create_app(
    settings: Settings | None = None,
    llm: LLM | None = None,
    kb: KnowledgeClient | None = None,
    storage: Storage | None = None,
) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        nonlocal kb
        mcp_client: MCPKnowledgeClient | None = None
        if kb is None:
            if settings.use_mcp:
                try:
                    mcp_client = MCPKnowledgeClient()
                    await mcp_client.connect()
                    kb = mcp_client
                    log.info("Conectado al servidor MCP recetia-kb: %s", mcp_client.tools)
                except Exception as exc:  # pragma: no cover - depende del entorno
                    log.warning("MCP no disponible (%s); usando base local", exc)
                    kb = LocalKnowledgeClient()
            else:
                kb = LocalKnowledgeClient()
        app.state.kb = kb
        app.state.llm = llm or build_llm(settings)
        app.state.storage = storage or Storage(settings.db_path)
        app.state.orchestrator = Orchestrator(
            app.state.llm, kb, app.state.storage, settings.max_recipes
        )
        yield
        if mcp_client is not None:
            await mcp_client.close()

    app = FastAPI(title="RecetIA", version=__version__, lifespan=lifespan,
                  description="Sugerencia y ajuste de recetas con IA generativa multiagente")

    @app.exception_handler(DomainError)
    async def _domain_error(_: Request, exc: DomainError):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    def _require_session(request: Request, sid: str) -> None:
        if not request.app.state.storage.session_exists(sid):
            raise HTTPException(status_code=404, detail="Sesión no encontrada")

    @app.get("/api/health")
    async def health(request: Request):
        st = request.app.state
        return {
            "status": "ok",
            "version": __version__,
            "llm": st.llm.name,
            "knowledge_base": st.kb.transport,
            "mcp_tools": getattr(st.kb, "tools", []),
        }

    @app.post("/api/sessions", status_code=201)
    async def create_session(request: Request):
        return {"session_id": request.app.state.storage.create_session()}

    @app.get("/api/sessions/{sid}", response_model=SessionView)
    async def get_session(sid: str, request: Request):
        _require_session(request, sid)
        return request.app.state.storage.session_view(sid)

    @app.post("/api/sessions/{sid}/suggestions", response_model=SuggestResponse)
    async def suggest(sid: str, body: SuggestRequest, request: Request):
        _require_session(request, sid)
        storage = request.app.state.storage
        storage.add_message(sid, "user", "Ingredientes: " + ", ".join(body.ingredients))
        result = await request.app.state.orchestrator.suggest(sid, body.ingredients, body.max_recipes)
        storage.add_message(
            sid, "assistant",
            "Te propongo: " + "; ".join(r.title for r in result.recipes), "new_ingredients",
        )
        return result

    @app.post("/api/sessions/{sid}/chat", response_model=ChatResponse)
    async def chat(sid: str, body: ChatRequest, request: Request):
        _require_session(request, sid)
        return await request.app.state.orchestrator.chat(sid, body.message, body.recipe_id)

    @app.get("/api/ingredients")
    async def search_ingredients(request: Request, q: str = Query("", max_length=40),
                                 limit: int = Query(8, ge=1, le=30)):
        return {"items": await request.app.state.kb.search_ingredients(q, limit)}

    @app.get("/api/stats/agents")
    async def agent_stats(request: Request):
        return {"agents": request.app.state.storage.agent_stats()}

    @app.get("/", include_in_schema=False)
    async def index():
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR, check_dir=False), name="static")
    return app


app = create_app()
