"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import ask, graph, notes, search, vault
from app.config import settings
from app.database import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan events."""
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UI_DIR = Path(__file__).resolve().parent / "ui"
if UI_DIR.exists():
    app.mount("/ui", StaticFiles(directory=str(UI_DIR)), name="ui")


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "vault_path": str(settings.vault_path),
    }


@app.get("/prototype")
async def prototype_page() -> FileResponse:
    """Serve the home prototype page."""
    return FileResponse(UI_DIR / "home.html")


@app.get("/prototype/import")
async def prototype_import_page() -> FileResponse:
    """Serve the import prototype page."""
    return FileResponse(UI_DIR / "import.html")


@app.get("/prototype/vault")
async def prototype_vault_page() -> FileResponse:
    """Serve the vault graph visualization page."""
    return FileResponse(UI_DIR / "vault.html")


app.include_router(notes.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")
app.include_router(ask.router, prefix="/api/v1")
app.include_router(vault.router, prefix="/api/v1")
app.include_router(graph.router, prefix="/api/v1")
