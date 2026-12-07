"""QUANTUM game server."""

from __future__ import annotations

import mimetypes
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.api.routes import router
from app.content.loader import get_store
from app.db import init_db
from app.engine.executor import get_executor


# Windows takes MIME types from the registry, where .js is sometimes text/plain: browsers refuse module scripts
# served that way, and the built game would load as a blank page.
for _suffix, _type in {
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".wasm": "application/wasm",
    ".woff2": "font/woff2",
}.items():
    mimetypes.add_type(_type, _suffix)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    get_store()
    # Warm the sandbox interpreter in the background so the first Run is not the slow one.
    threading.Thread(target=lambda: get_executor().warm(), daemon=True).start()
    yield


app = FastAPI(title="QUANTUM: The Quantitative Investment Lab", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

if (config.FRONTEND_DIST / "index.html").exists() and (config.FRONTEND_DIST / "assets").is_dir():
    # Production-style: serve the built game from the same origin as the API.
    app.mount("/assets", StaticFiles(directory=config.FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        candidate = config.FRONTEND_DIST / path
        if path and candidate.is_file() and config.FRONTEND_DIST in candidate.resolve().parents:
            return FileResponse(candidate)
        return FileResponse(config.FRONTEND_DIST / "index.html")
