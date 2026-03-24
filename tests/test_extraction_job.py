"""
Tests for jobs/extraction_job.py

Run:  pytest tests/test_extraction_job.py -v
"""

import json
import os
from unittest.mock import MagicMock, call, patch

import pytest

os.environ.setdefault("CATALOG", "ausnet_process_intel_catalog")
os.environ.setdefault("SQL_WAREHOUSE_ID", "test-warehouse")
os.environ.setdefault("IE_ENDPOINT_NAME", "ausnet-process-step-extractor")
os.environ.setdefault("APP_BASE_URL", "https://ausnet-process-intel-test.databricksapps.com")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_SESSIONS = [
    {
        "session_id": "sess-001",
        "process_id": "proc-abc-123",
        "process_name": "Meter Connection",
        "sme_email": "alice@ausnet.com",
        "sme_role": "Field Operations Manager",
    }
]

SAMPLE_TRANSCRIPT_ROWS = [
    {"user_message": "A customer submits a request.", "agent_message": "What happens next?"},
    {"user_message": "Planning reviews it.", "agent_message": "Which system do they use?"},
    {"user_message": "They use SAP.", "agent_message": "Great, thank you."},
]

SAMPLE_STEPS = [
    {
        "step_number": 1,
        "step_description": "Customer submits connection request",
        "step_owner": "Customer",
        "step_type": "office",
        "system_used": "Customer Portal",
        "is_decision_point": False,
        "decision_condition": None,
        "exception_path": None,
        "handoff_to": "Planning Team",
        "regulatory_checkpoint": False,
        "confidence": "high",
        "needs_followup": False,
    },
    {
        "step_number": 2,
        "step_description": "Planning team reviews request in SAP",
        "step_owner": "Planning Team",
        "step_type": "office",
        "system_used": "SAP",
        "is_decision_point": True,
        "decision_condition": "Feasible vs not feasible",
        "exception_path": "Reject and notify customer",
        "handoff_to": "Field Operations",
        "regulatory_checkpoint": False,
        "confidence": "high",
        "needs_followup": False,
    },
    {
        "step_number": 3,
        "step_description": "Site inspection by field technician",
        "step_owner": None,       # missing — should trigger followup
        "step_type": "field",
        "system_used": None,
        "is_decision_point": False,
        "decision_condition": None,
        "exception_path": None,
        "handoff_to": None,
        "regulatory_checkpoint": True,
        "confidence": "low",
        "needs_followup": True,
    },
]


def make_sql_result(rows: list[dict]):
    """Build a mock StatementState result."""
    from unittest.mock import MagicMock
    from databricks.sdk.service.sql import StatementState

    if not rows:
        result = MagicMock()
        result.status.state = StatementState.SUCCEEDED
        result.manifest.schema.columns = []
        result.result.data_array = []
        return result

    cols = list(rows[0].keys())
    mock_cols = [MagicMock(name=c) for c in cols]
    for m, c in zip(mock_cols, cols):
        m.name = c

    result = MagicMock()
    result.status.state = StatementState.SUCCEEDED
    result.manifest.schema.columns = mock_cols
    result.result.data_array = [[row.get(c) for c in cols] for row in rows]
    return result


# ---------------------------------------------------------------------------
# find_unprocessed_sessions
# ---------------------------------------------------------------------------

def test_find_unprocessed_sessions_returns_list():
    from jobs.extraction_job import find_unprocessed_sessions

    mock_w = MagicMock()
    mock_w.statement_execution.execute_statement.return_value = make_sql_result(SAMPLE_SESSIONS)

    result = find_unprocessed_sessions(mock_w)
    assert len(result) == 1
    assert result[0]["session_id"] == "sess-001"
    assert result[0]["process_name"] == "Meter Connection"


def test_find_unprocessed_sessions_empty():
    from jobs.extraction_job import find_unprocessed_sessions

    mock_w = MagicMock()
    mock_w.statement_execution.execute_statement.return_value = make_sql_result([])

    result = find_unprocessed_sessions(mock_w)
    assert result == []


# ---------------------------------------------------------------------------
# reconstruct_transcript
# ---------------------------------------------------------------------------

def test_reconstruct_transcript_formats_correctly():
    from jobs.extraction_job import reconstruct_transcript

    mock_w = MagicMock()
    mock_w.statement_execution.execute_statement.return_value = make_sql_result(
        SAMPLE_TRANSCRIPT_ROWS
    )

    transcript, summary = reconstruct_transcript(mock_w, "sess-001")
    assert "SME: A customer submits a request." in transcript
    assert "Agent: What happens next?" in transcript
    assert summary == "Great, thank you."


def test_reconstruct_transcript_empty():
    from jobs.extraction_job import reconstruct_transcript

    mock_w = MagicMock()
    mock_w.statement_execution.execute_statement.return_value = make_sql_result([])

    transcript, summary = reconstruct_transcript(mock_w, "sess-empty")
    assert transcript == ""
    assert summary == ""


# ---------------------------------------------------------------------------
# extract_steps_via_ie
# ---------------------------------------------------------------------------

def test_extract_steps_parses_json():
    with patch("jobs.extraction_job.Config"), \
         patch("jobs.extraction_job.OpenAI") as mock_openai:
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.return_value.choices[
            0
        ].message.content = json.dumps({"steps": SAMPLE_STEPS})

        from jobs.extraction_job import extract_steps_via_ie

        steps = extract_steps_via_ie("SME: test transcript")
        assert len(steps) == 3
        assert steps[0]["step_number"] == 1
        assert steps[1]["system_used"] == "SAP"


def test_extract_steps_handles_empty_response():
    with patch("jobs.extraction_job.Config"), \
         patch("jobs.extraction_job.OpenAI") as mock_openai:
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.return_value.choices[
            0
        ].message.content = "{}"

        from jobs.extraction_job import extract_steps_via_ie

        steps = extract_steps_via_ie("SME: test")
        assert steps == []


# ---------------------------------------------------------------------------
# write_steps
# ---------------------------------------------------------------------------

def test_write_steps_inserts_rows():
    from jobs.extraction_job import write_steps

    mock_w = MagicMock()
    mock_w.statement_execution.execute_statement.return_value = make_sql_result([])

    count = write_steps(mock_w, SAMPLE_STEPS, SAMPLE_SESSIONS[0])
    assert count == 3
    assert mock_w.statement_execution.execute_statement.call_count == 3


def test_write_steps_empty_list():
    from jobs.extraction_job import write_steps

    mock_w = MagicMock()
    count = write_steps(mock_w, [], SAMPLE_SESSIONS[0])
    assert count == 0
    mock_w.statement_execution.execute_statement.assert_not_called()


def test_write_steps_continues_on_error():
    from jobs.extraction_job import write_steps

    mock_w = MagicMock()
    # First INSERT fails, second and third succeed
    mock_w.statement_execution.execute_statement.side_effect = [
        Exception("write error"),
        make_sql_result([]),
        make_sql_result([]),
    ]
    count = write_steps(mock_w, SAMPLE_STEPS, SAMPLE_SESSIONS[0])
    assert count == 2  # 2 out of 3 succeeded


# ---------------------------------------------------------------------------
# write_followups_for_session
# ---------------------------------------------------------------------------

def test_write_followups_creates_record():
    from jobs.extraction_job import write_followups_for_session

    mock_w = MagicMock()
    mock_w.statement_execution.execute_statement.return_value = make_sql_result([])

    count = write_followups_for_session(mock_w, SAMPLE_STEPS, SAMPLE_SESSIONS[0])
    assert count == 1  # 1 step has needs_followup=True
    mock_w.statement_execution.execute_statement.assert_called_once()


def test_write_followups_no_followup_steps():
    from jobs.extraction_job import write_followups_for_session

    mock_w = MagicMock()
    steps_no_followup = [s for s in SAMPLE_STEPS if not s.get("needs_followup")]

    count = write_followups_for_session(mock_w, steps_no_followup, SAMPLE_SESSIONS[0])
    assert count == 0
    mock_w.statement_execution.execute_statement.assert_not_called()


# ---------------------------------------------------------------------------
# Full pipeline integration test
# ---------------------------------------------------------------------------

@patch("jobs.extraction_job.find_unprocessed_sessions", return_value=[])
def test_pipeline_no_sessions(mock_find):
    from jobs.extraction_job import run_extraction_pipeline

    result = run_extraction_pipeline()
    assert result["sessions_processed"] == 0
    assert result["steps_extracted"] == 0


@patch("jobs.extraction_job.SupervisorAgent")
@patch("jobs.extraction_job.ingest_to_ka_volume")
@patch("jobs.extraction_job.write_followups_for_session", return_value=1)
@patch("jobs.extraction_job.write_steps", return_value=3)
@patch("jobs.extraction_job.extract_steps_via_ie", return_value=SAMPLE_STEPS)
@patch("jobs.extraction_job.reconstruct_transcript",
       return_value=("SME: test\nAgent: ok", "Summary"))
@patch("jobs.extraction_job.find_unprocessed_sessions", return_value=SAMPLE_SESSIONS)
def test_pipeline_processes_session(
    mock_find, mock_transcript, mock_ie, mock_write,
    mock_followups, mock_ingest, mock_supervisor
):
    mock_supervisor.return_value.run_full_analysis.return_value = {"analysis": "OK"}

    from jobs.extraction_job import run_extraction_pipeline

    result = run_extraction_pipeline()
    assert result["sessions_processed"] == 1
    assert result["steps_extracted"] == 3
    assert result["followups_generated"] == 1
    assert result["errors"] == 0
    mock_ie.assert_called_once()
    mock_write.assert_called_once()
    mock_ingest.assert_called_once()
