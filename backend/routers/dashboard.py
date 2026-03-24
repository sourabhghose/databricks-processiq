import os

from fastapi import APIRouter, BackgroundTasks, Depends, Query

from backend.models.schemas import IngestDocumentRequest
from backend.services.delta_service import DeltaService
from backend.services.knowledge_service import KnowledgeService
from backend.services.supervisor_service import SupervisorService

router = APIRouter()

_delta: DeltaService | None = None
_knowledge: KnowledgeService | None = None
_supervisor: SupervisorService | None = None


def init_router(
    delta_service: DeltaService,
    knowledge_service: KnowledgeService,
    supervisor_service: SupervisorService,
) -> None:
    global _delta, _knowledge, _supervisor
    _delta = delta_service
    _knowledge = knowledge_service
    _supervisor = supervisor_service


@router.get("/steps")
async def get_steps(
    process_name: str | None = Query(None),
    confidence: str | None = Query(None),
    needs_followup: bool = Query(False),
):
    return _delta.get_steps(process_name, confidence, needs_followup)


@router.get("/gaps")
async def get_gaps():
    return _delta.get_gaps()


@router.get("/coverage")
async def get_coverage():
    return _delta.get_coverage_data()


@router.get("/processes")
async def get_processes():
    return _delta.get_distinct_processes()


@router.post("/generate-followups")
async def generate_followups():
    gaps = _delta.get_gaps()
    followups = []
    app_base = os.environ.get("APP_BASE_URL", "")
    for g in gaps[:20]:
        followups.append({
            "process_name": g["process_name"],
            "sme_email": g["source_sme_email"],
            "gap_reason": g["gap_reason"],
            "followup_url": f"{app_base}/interview?process={g['process_name']}&followup=true&context={g['gap_reason']}&prior_session={g['session_id']}",
            "email_subject": f"Follow-up needed: {g['process_name']} — {g['gap_reason']}",
            "email_body": f"Hi, we need clarification on step {g['step_number']} of the {g['process_name']} process: {g['gap_reason']}.",
            "session_id": g.get("session_id", ""),
            "process_id": "",
        })
    if followups:
        _delta.write_followups(followups)
    return _delta.get_followups()


def _run_extraction(session_id: str | None = None):
    import sys, os, logging
    logger = logging.getLogger(__name__)
    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        from jobs.extraction_job import run_extraction_pipeline
        result = run_extraction_pipeline(session_id=session_id)
        logger.info("Extraction complete: %s", result)
    except Exception as e:
        logger.error("Extraction failed: %s", e, exc_info=True)


@router.post("/run-extraction")
async def run_extraction(background_tasks: BackgroundTasks, body: dict | None = None):
    session_id = (body or {}).get("session_id")
    background_tasks.add_task(_run_extraction, session_id)
    if session_id:
        return {"message": f"Extraction started for session {session_id}. Refresh Process Steps in ~60 seconds."}
    return {"message": "Extraction started for all unprocessed sessions. Refresh Process Steps in ~60 seconds."}


@router.post("/run-supervisor")
async def run_supervisor(body: dict | None = None):
    process_name = (body or {}).get("process_name", "all processes")
    app_base = os.environ.get("APP_BASE_URL", "")
    if process_name and process_name != "all processes":
        return await _supervisor.run_gap_analysis(process_name)
    return await _supervisor.run_full_supervisor(app_base)


@router.get("/followups")
async def get_followups():
    return _delta.get_followups()


@router.post("/genie-query")
async def genie_query(body: dict | None = None):
    import asyncio
    import requests as _req
    from databricks.sdk import WorkspaceClient

    question = (body or {}).get("question", "")
    genie_space_id = os.environ.get("GENIE_SPACE_ID", "")
    if not genie_space_id:
        return {"error": "Genie space not configured"}
    if not question:
        return {"error": "No question provided"}

    try:
        w = WorkspaceClient()
        auth = w.config.authenticate()
        host = w.config.host.rstrip("/")
        # Ensure host has https:// prefix (required in Databricks Apps env)
        if host and not host.startswith("http"):
            host = f"https://{host}"
        headers = {**auth, "Content-Type": "application/json"}

        # Start a conversation
        r = _req.post(
            f"{host}/api/2.0/genie/spaces/{genie_space_id}/start-conversation",
            headers=headers,
            json={"content": question},
            timeout=30,
        )
        if r.status_code != 200:
            return {"error": f"Genie API error {r.status_code}: {r.text[:200]}"}

        data = r.json()
        conv_id = (data.get("conversation") or {}).get("id") or data.get("conversation_id", "")
        msg_id = (data.get("message") or {}).get("id") or data.get("message_id", "")

        if not conv_id or not msg_id:
            return {"error": "Could not parse conversation IDs", "raw": data}

        # Poll for completion using asyncio.sleep (non-blocking)
        for _ in range(60):
            await asyncio.sleep(2)
            poll = _req.get(
                f"{host}/api/2.0/genie/spaces/{genie_space_id}/conversations/{conv_id}/messages/{msg_id}",
                headers=auth,
                timeout=10,
            )
            if poll.status_code != 200:
                return {"error": f"Poll error {poll.status_code}: {poll.text[:200]}"}
            msg_data = poll.json()
            status = msg_data.get("status", "")
            if status == "COMPLETED":
                attachments = msg_data.get("attachments", [])
                result: dict = {"status": "COMPLETED", "attachments": attachments}

                # Fetch SQL query results if present
                for att in attachments:
                    if "query" in att:
                        try:
                            qr = _req.get(
                                f"{host}/api/2.0/genie/spaces/{genie_space_id}/conversations/{conv_id}/messages/{msg_id}/query-result",
                                headers=auth,
                                timeout=10,
                            )
                            if qr.status_code == 200:
                                result["query_result"] = qr.json()
                        except Exception:
                            pass
                        break
                return result
            elif status in ("FAILED", "CANCELLED", "QUERY_RESULT_EXPIRED"):
                err_detail = msg_data.get("error") or msg_data.get("error_message") or str(msg_data)[:300]
                return {"error": f"Genie query {status}: {err_detail}"}

        return {"error": "Timeout waiting for Genie response"}
    except Exception as e:
        return {"error": str(e)}


@router.get("/agent-bricks-status")
async def agent_bricks_status():
    from databricks.sdk import WorkspaceClient
    w = WorkspaceClient()

    ka_status = _knowledge.get_ka_status()
    genie_space_id = os.environ.get("GENIE_SPACE_ID", "")

    # Fetch Genie space display name
    genie_name = "Process Intelligence Explorer"
    if genie_space_id:
        try:
            import requests as _req
            token = w.config.authenticate().get("Authorization", "")
            host = w.config.host.rstrip("/")
            if host and not host.startswith("http"):
                host = f"https://{host}"
            r = _req.get(f"{host}/api/2.0/data-rooms/{genie_space_id}",
                         headers={"Authorization": token}, timeout=10)
            if r.status_code == 200:
                genie_name = r.json().get("display_name", genie_name)
        except Exception:
            pass

    return {
        "ka_endpoint_name": ka_status["endpoint_name"],
        "ka_status": ka_status["status"],
        "ka_document_count": ka_status["document_count"],
        "ie_endpoint_name": "",
        "ie_status": "NOT_CONFIGURED",
        "genie_space_id": genie_space_id,
        "genie_space_name": genie_name,
        "genie_status": "CONFIGURED" if genie_space_id else "NOT_CONFIGURED",
        "mas_endpoint_name": "",
        "mas_status": "NOT_CONFIGURED",
        "mas_agents_count": 0,
    }


@router.post("/ingest-document")
async def ingest_document(request: IngestDocumentRequest):
    _knowledge.ingest_completed_interview(
        session_id="manual-upload",
        process_name=request.process_name,
        summary=f"Document uploaded: {request.file_path} (type: {request.doc_type})",
    )
    return {
        "file_written": request.file_path,
        "message": "Document uploaded. KA will index on next sync.",
    }


@router.get("/risk-scores")
async def get_risk_scores():
    return _delta.get_risk_scores()


@router.get("/sme-coverage")
async def get_sme_coverage():
    return _delta.get_sme_coverage()


@router.get("/enriched-gaps")
async def get_enriched_gaps():
    return _delta.get_enriched_gaps()
