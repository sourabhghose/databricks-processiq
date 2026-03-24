from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from backend.models.schemas import SendMessageRequest, StartInterviewRequest
from backend.services.agent_service import AgentService

router = APIRouter()

_agent_service: AgentService | None = None


def get_agent_service() -> AgentService:
    assert _agent_service is not None
    return _agent_service


def init_router(agent_service: AgentService) -> None:
    global _agent_service
    _agent_service = agent_service


@router.post("/start")
async def start_interview(
    request: StartInterviewRequest,
    svc: AgentService = Depends(get_agent_service),
):
    try:
        return await svc.start_interview(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/message")
async def send_message(
    request: SendMessageRequest,
    svc: AgentService = Depends(get_agent_service),
):
    return StreamingResponse(
        svc.stream_response(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/sessions")
async def list_sessions(svc: AgentService = Depends(get_agent_service)):
    from backend.services.delta_service import DeltaService
    return svc.delta.get_sessions()


@router.get("/session/{session_id}")
async def get_session(session_id: str, svc: AgentService = Depends(get_agent_service)):
    return svc.delta.get_conversation_history(session_id)


@router.get("/session/{session_id}/transcript")
async def get_transcript(session_id: str, svc: AgentService = Depends(get_agent_service)):
    return svc.delta.get_conversation_history(session_id)


@router.post("/session/{session_id}/reset")
async def reset_session(session_id: str, svc: AgentService = Depends(get_agent_service)):
    """Clear downstream data (steps, followups) and mark session as editable."""
    try:
        result = svc.delta.reset_session_downstream(session_id)
        # Clear process map cache for the affected process
        from backend.services.process_map_service import _cache
        process_rows = svc.delta.get_conversation_history(session_id)
        if process_rows:
            process_name = process_rows[0].get("process_name") or ""
            _cache.pop(process_name, None)
        return {"session_id": session_id, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
