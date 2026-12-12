from contextlib import asynccontextmanager
import json
import logging
from pathlib import Path
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.rag import RagEngine
from app.schemas import ChatRequest, ChatResponse, HealthResponse, ManifestSource

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the embedding model and Chroma collection once at startup."""
    try:
        app.state.rag_engine = RagEngine.from_settings()
        logger.info("RAG engine ready (%d chunks indexed).", app.state.rag_engine.chunk_count())
    except Exception as exc:
        logger.error("Failed to initialize RAG engine: %s", exc)
        app.state.rag_engine = None
    yield


app = FastAPI(
    title="Intelligent Logistics Assistant API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info("%s %s -> %d (%.1f ms)", request.method, request.url.path, response.status_code, elapsed_ms)
    return response


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    engine: RagEngine | None = getattr(app.state, "rag_engine", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="Vector store is not available.")
    try:
        chunks = engine.chunk_count()
    except Exception:
        raise HTTPException(status_code=503, detail="Failed to query vector store.")
    return HealthResponse(status="ok", chunks=chunks)


@app.get("/sources", response_model=list[ManifestSource])
def sources() -> list[ManifestSource]:
    manifest_file = Path(settings.manifest_path)
    if not manifest_file.exists():
        raise HTTPException(status_code=503, detail="Document manifest not found.")
    try:
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        files = data.get("files", [])
        return [
            ManifestSource(
                id=entry["id"],
                title=entry["title"],
                date=entry.get("date"),
                language=entry["language"],
                domain=entry.get("domain", []),
                summary=entry.get("summary", ""),
            )
            for entry in files
        ]
    except Exception:
        raise HTTPException(status_code=503, detail="Failed to read document manifest.")


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    engine: RagEngine | None = getattr(app.state, "rag_engine", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="RAG engine is not initialized.")
    try:
        return engine.answer(payload.question, payload.history)
    except Exception as exc:
        logger.error("Chat request failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="The assistant service is temporarily unavailable.",
        )
