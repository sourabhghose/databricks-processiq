"""
Tests for backend/services/knowledge_service.py

Run:  pytest tests/test_knowledge_service.py -v
"""

import os
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("CATALOG", "ausnet_process_intel_catalog")
os.environ.setdefault("KA_ENDPOINT_NAME", "ausnet-process-knowledge-base")


@pytest.fixture
def mock_openai_client():
    client = MagicMock()
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = (
        "The Meter Connection process begins when a customer submits a request. "
        "Steps: 1) Planning review 2) Site inspection 3) Connection work."
    )
    client.chat.completions.create.return_value = response
    return client


@pytest.fixture
def knowledge_service(mock_openai_client):
    with patch("backend.services.knowledge_service.KnowledgeService.__init__",
               return_value=None):
        from backend.services.knowledge_service import KnowledgeService

        svc = KnowledgeService.__new__(KnowledgeService)
        svc.client = mock_openai_client
        svc.ka_endpoint = "ausnet-process-knowledge-base"
        return svc


# ---------------------------------------------------------------------------
# retrieve_context_for_process
# ---------------------------------------------------------------------------

def test_retrieve_context_returns_string(knowledge_service):
    result = knowledge_service.retrieve_context_for_process("Meter Connection")
    assert isinstance(result, str)
    assert len(result) > 0


def test_retrieve_context_uses_default_query(knowledge_service):
    knowledge_service.retrieve_context_for_process("Fault Restoration")
    call_args = knowledge_service.client.chat.completions.create.call_args
    messages = call_args.kwargs.get("messages") or call_args.args[0] if call_args.args else []
    # Should mention the process name in the query
    content = str(call_args)
    assert "Fault Restoration" in content


def test_retrieve_context_custom_query(knowledge_service):
    knowledge_service.retrieve_context_for_process(
        "Meter Connection",
        query="Who owns the meter board compliance step?"
    )
    content = str(knowledge_service.client.chat.completions.create.call_args)
    assert "meter board" in content.lower()


def test_retrieve_context_handles_ka_error(knowledge_service):
    knowledge_service.client.chat.completions.create.side_effect = Exception("KA offline")
    result = knowledge_service.retrieve_context_for_process("Unknown Process")
    assert "No prior documentation found" in result


def test_retrieve_context_empty_response(knowledge_service):
    knowledge_service.client.chat.completions.create.return_value.choices[
        0
    ].message.content = None
    result = knowledge_service.retrieve_context_for_process("Meter Connection")
    assert "No prior documentation found" in result


# ---------------------------------------------------------------------------
# answer_process_question
# ---------------------------------------------------------------------------

def test_answer_process_question_returns_dict(knowledge_service):
    result = knowledge_service.answer_process_question("Who owns the planning step?",
                                                        "Meter Connection")
    assert "answer" in result
    assert "sources" in result
    assert isinstance(result["answer"], str)
    assert isinstance(result["sources"], list)


def test_answer_process_question_includes_process_name(knowledge_service):
    knowledge_service.answer_process_question("What system is used?", "Fault Restoration")
    content = str(knowledge_service.client.chat.completions.create.call_args)
    assert "Fault Restoration" in content


def test_answer_process_question_no_process(knowledge_service):
    result = knowledge_service.answer_process_question("What SOPs exist?")
    assert "answer" in result


def test_answer_process_question_handles_error(knowledge_service):
    knowledge_service.client.chat.completions.create.side_effect = Exception("timeout")
    result = knowledge_service.answer_process_question("What is the process?")
    assert "Error" in result["answer"] or "error" in result["answer"].lower()


# ---------------------------------------------------------------------------
# ingest_completed_interview
# ---------------------------------------------------------------------------

@patch("backend.services.knowledge_service.WorkspaceClient")
def test_ingest_completed_interview_uploads_file(mock_wc, knowledge_service):
    mock_w = MagicMock()
    mock_wc.return_value = mock_w

    knowledge_service.ingest_completed_interview(
        session_id="sess-001",
        process_name="Meter Connection",
        summary="The process involves 5 steps starting with a customer request.",
    )

    mock_w.files.upload.assert_called_once()
    call_args = mock_w.files.upload.call_args
    file_path = call_args.args[0]
    assert "meter_connection" in file_path.lower() or "Meter_Connection" in file_path
    assert "sess-001" in file_path


@patch("backend.services.knowledge_service.WorkspaceClient")
def test_ingest_completed_interview_handles_error(mock_wc, knowledge_service):
    mock_wc.return_value.files.upload.side_effect = Exception("Volume not found")
    # Should not raise — errors are logged and swallowed
    knowledge_service.ingest_completed_interview(
        "sess-002", "Fault Restoration", "Summary text"
    )


# ---------------------------------------------------------------------------
# get_ka_status
# ---------------------------------------------------------------------------

@patch("backend.services.knowledge_service.WorkspaceClient")
def test_get_ka_status_returns_dict(mock_wc, knowledge_service):
    mock_endpoint = MagicMock()
    mock_endpoint.state.ready = "READY"
    mock_wc.return_value.serving_endpoints.get.return_value = mock_endpoint

    result = knowledge_service.get_ka_status()
    assert "endpoint_name" in result
    assert "status" in result
    assert "document_count" in result


@patch("backend.services.knowledge_service.WorkspaceClient")
def test_get_ka_status_handles_error(mock_wc, knowledge_service):
    mock_wc.return_value.serving_endpoints.get.side_effect = Exception("Not found")

    result = knowledge_service.get_ka_status()
    assert result["status"] == "UNKNOWN"
