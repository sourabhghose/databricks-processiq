"""
Tests for the FastAPI backend (backend/main.py and routers).

Run:  pytest tests/test_api.py -v
"""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("SERVING_ENDPOINT_NAME", "claude-sonnet-4-5")
os.environ.setdefault("CATALOG", "ausnet_process_intel_catalog")
os.environ.setdefault("SQL_WAREHOUSE_ID", "test-warehouse")
os.environ.setdefault("KA_ENDPOINT_NAME", "")
os.environ.setdefault("MAS_ENDPOINT_NAME", "")
os.environ.setdefault("IE_ENDPOINT_NAME", "")
os.environ.setdefault("GENIE_SPACE_ID", "")
os.environ.setdefault("APP_BASE_URL", "https://test.databricksapps.com")


# ---------------------------------------------------------------------------
# App fixture
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def client():
    with patch("backend.services.get_openai_client") as mock_client_fn, \
         patch("backend.services.delta_service.WorkspaceClient") as mock_wc:
        mock_client_fn.return_value = MagicMock()
        mock_wc.return_value = MagicMock()

        from backend.main import app

        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


# ---------------------------------------------------------------------------
# Health / root
# ---------------------------------------------------------------------------

def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json().get("status") == "ok"


def test_metrics_endpoint(client):
    resp = client.get("/metrics")
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Dashboard endpoints
# ---------------------------------------------------------------------------

@patch("backend.routers.dashboard.delta_service")
def test_get_steps_empty(mock_delta, client):
    mock_delta.get_steps.return_value = []
    resp = client.get("/api/dashboard/steps")
    assert resp.status_code == 200
    assert resp.json() == []


@patch("backend.routers.dashboard.delta_service")
def test_get_steps_with_process_filter(mock_delta, client):
    mock_delta.get_steps.return_value = [
        {
            "process_name": "Meter Connection",
            "step_number": 1,
            "step_description": "Customer submits request",
            "step_owner": "Customer",
            "step_type": "office",
            "system_used": "Portal",
            "is_decision_point": False,
            "decision_condition": None,
            "exception_path": None,
            "handoff_to": "Planning",
            "regulatory_checkpoint": False,
            "confidence": "high",
            "needs_followup": False,
            "source_sme_email": "alice@ausnet.com",
        }
    ]
    resp = client.get("/api/dashboard/steps?process_name=Meter+Connection")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["process_name"] == "Meter Connection"


@patch("backend.routers.dashboard.delta_service")
def test_get_gaps(mock_delta, client):
    mock_delta.get_gaps.return_value = [
        {
            "process_name": "Meter Connection",
            "step_number": 3,
            "step_description": "Site inspection",
            "source_sme_email": "alice@ausnet.com",
            "session_id": "sess-001",
            "gap_reason": "low confidence",
        }
    ]
    resp = client.get("/api/dashboard/gaps")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["gap_reason"] == "low confidence"


@patch("backend.routers.dashboard.delta_service")
def test_get_processes(mock_delta, client):
    mock_delta.get_distinct_processes.return_value = [
        "Meter Connection", "Fault Restoration"
    ]
    resp = client.get("/api/dashboard/processes")
    assert resp.status_code == 200
    assert "Meter Connection" in resp.json()


@patch("backend.routers.dashboard.delta_service")
def test_get_coverage(mock_delta, client):
    mock_delta.get_coverage_data.return_value = [
        {"process_name": "Meter Connection", "dimension": "TRIGGER", "coverage": 1.0},
        {"process_name": "Meter Connection", "dimension": "STEPS", "coverage": 0.5},
    ]
    resp = client.get("/api/dashboard/coverage")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2


@patch("backend.routers.dashboard.delta_service")
def test_get_followups(mock_delta, client):
    mock_delta.get_followups.return_value = []
    resp = client.get("/api/dashboard/followups")
    assert resp.status_code == 200
    assert resp.json() == []


@patch("backend.routers.dashboard.delta_service")
def test_agent_bricks_status(mock_delta, client):
    resp = client.get("/api/dashboard/agent-bricks-status")
    assert resp.status_code == 200
    data = resp.json()
    assert "ka_endpoint_name" in data
    assert "mas_endpoint_name" in data


# ---------------------------------------------------------------------------
# Interview endpoints
# ---------------------------------------------------------------------------

@patch("backend.routers.interview.agent_service")
def test_start_interview(mock_agent, client):
    mock_agent.start_interview = AsyncMock(return_value={
        "session_id": "sess-new-001",
        "opening_message": "Hello! Let's document the Meter Connection process.",
        "retrieved_sources": [],
    })
    resp = client.post("/api/interview/start", json={
        "process_name": "Meter Connection",
        "sme_name": "Alice Smith",
        "sme_email": "alice@ausnet.com",
        "sme_role": "Field Operations Manager",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "session_id" in data
    assert "opening_message" in data


@patch("backend.routers.interview.delta_service")
def test_list_sessions(mock_delta, client):
    mock_delta.get_sessions.return_value = [
        {
            "session_id": "sess-001",
            "process_name": "Meter Connection",
            "sme_email": "alice@ausnet.com",
            "status": "complete",
            "created_at": "2026-03-01T10:00:00",
            "step_count": 5,
        }
    ]
    resp = client.get("/api/interview/sessions")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


# ---------------------------------------------------------------------------
# Process map endpoint
# ---------------------------------------------------------------------------

@patch("backend.routers.process_map.process_map_service")
def test_get_process_map(mock_svc, client):
    mock_svc.generate_mermaid = AsyncMock(return_value=MagicMock(
        process_name="Meter Connection",
        mermaid="flowchart TD\n  N1((Start)) --> N2[Step 1]",
        node_count=2,
        edge_count=1,
        has_regulatory_steps=False,
        generated_at="2026-03-01T10:00:00",
    ))
    resp = client.get("/api/process-map/Meter%20Connection")
    assert resp.status_code == 200
    data = resp.json()
    assert "mermaid" in data
    assert "flowchart" in data["mermaid"]


@patch("backend.routers.process_map.process_map_service")
def test_get_process_map_not_found(mock_svc, client):
    from fastapi import HTTPException

    mock_svc.generate_mermaid = AsyncMock(
        side_effect=HTTPException(status_code=404, detail="No steps found")
    )
    resp = client.get("/api/process-map/Nonexistent%20Process")
    assert resp.status_code == 404
