from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import mcp, pi_agent, projects, sessions

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="ReqFlow backend API with Pi (https://pi.dev/) RPC agent integration",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(sessions.router)
app.include_router(mcp.router)
app.include_router(pi_agent.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "req-flow-backend"}
