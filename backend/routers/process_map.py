import json

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from backend.services.process_map_service import ProcessMapService

router = APIRouter()

_service: ProcessMapService | None = None


def init_router(service: ProcessMapService) -> None:
    global _service
    _service = service


@router.get("/{process_name}")
async def get_process_map(process_name: str):
    return await _service.generate_mermaid(process_name)


@router.get("/{process_name}/export")
async def export_process_map(process_name: str, format: str = "mermaid"):
    result = await _service.generate_mermaid(process_name)
    if format == "json":
        return Response(
            content=json.dumps(result.model_dump(), indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{process_name}_process_map.json"'},
        )
    return Response(
        content=result.mermaid,
        media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{process_name}_process_map.mmd"'},
    )
