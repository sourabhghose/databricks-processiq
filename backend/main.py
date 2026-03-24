import asyncio
import logging
import os
import sys

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.routers import dashboard, interview, process_map
from backend.services.agent_service import AgentService
from backend.services.delta_service import DeltaService
from backend.services.knowledge_service import KnowledgeService
from backend.services.process_map_service import ProcessMapService
from backend.services.supervisor_service import SupervisorService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

app = FastAPI(title="AusNet Process Intelligence API", version="3.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


logger = logging.getLogger(__name__)


def _init_services() -> None:
    """Initialize all services synchronously (runs in a thread to avoid blocking the event loop)."""
    delta_service = DeltaService()
    knowledge_service = KnowledgeService()
    agent_service = AgentService(delta_service, knowledge_service)
    process_map_service = ProcessMapService(delta_service, knowledge_service)
    supervisor_service = SupervisorService(delta_service)

    interview.init_router(agent_service)
    dashboard.init_router(delta_service, knowledge_service, supervisor_service)
    process_map.init_router(process_map_service)


@app.on_event("startup")
async def startup():
    try:
        await asyncio.to_thread(_init_services)
        logger.info("All services initialized successfully")
    except BaseException as e:
        logger.error("Startup initialization failed: %s", e, exc_info=True)
        # App stays up — individual route handlers will return errors gracefully


app.include_router(interview.router, prefix="/api/interview")
app.include_router(dashboard.router, prefix="/api/dashboard")
app.include_router(process_map.router, prefix="/api/process-map")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/metrics")
async def metrics():
    return {"status": "ok"}


dist_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "dist")
if os.path.isdir(os.path.join(dist_dir, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(dist_dir, "assets")), name="assets")


@app.get("/{full_path:path}")
async def serve_react(full_path: str):
    index = os.path.join(dist_dir, "index.html")
    if os.path.isfile(index):
        return FileResponse(index)
    return {"message": "Frontend not built. Run: cd frontend && npm run build"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
