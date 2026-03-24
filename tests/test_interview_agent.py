"""
Tests for agents/interview_agent.py

Run:  pytest tests/test_interview_agent.py -v
"""

import json
import os
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("SERVING_ENDPOINT_NAME", "claude-sonnet-4-5")
os.environ.setdefault("CATALOG", "ausnet_process_intel_catalog")
os.environ.setdefault("SQL_WAREHOUSE_ID", "test-warehouse")
os.environ.setdefault("KA_ENDPOINT_NAME", "")
os.environ.setdefault("IE_ENDPOINT_NAME", "")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_state():
    return {
        "messages": [],
        "process_name": "Meter Connection",
        "sme_name": "Alice Smith",
        "sme_email": "alice@ausnet.com",
        "sme_role": "Field Operations Manager",
        "dimensions_covered": [],
        "partial_context": "",
        "retrieved_sources": [],
        "interview_complete": False,
        "followup_mode": False,
        "followup_context": "",
        "_session_id": "test-session-001",
    }


@pytest.fixture
def state_with_history(sample_state):
    sample_state["messages"] = [
        {"role": "assistant", "content": "What triggers the Meter Connection process?"},
        {"role": "user", "content": "A customer submits a new connection request via the portal."},
        {"role": "assistant", "content": "Who is responsible for reviewing the request?"},
        {"role": "user", "content": "The planning team reviews it within 2 business days."},
    ]
    return sample_state


@pytest.fixture
def fully_covered_state(sample_state):
    from agents.interview_agent import DIMENSIONS
    sample_state["dimensions_covered"] = list(DIMENSIONS)
    sample_state["messages"] = [
        {"role": "user", "content": "Yes, that all looks correct."}
    ]
    return sample_state


# ---------------------------------------------------------------------------
# Graph structure tests
# ---------------------------------------------------------------------------

def test_graph_compiles():
    """The LangGraph graph should compile without errors."""
    from langgraph.checkpoint.memory import MemorySaver
    from agents.interview_agent import build_graph

    graph = build_graph().compile(checkpointer=MemorySaver())
    assert graph is not None


def test_dimensions_constant():
    from agents.interview_agent import DIMENSIONS

    assert len(DIMENSIONS) == 7
    for dim in ["TRIGGER", "STEPS", "OWNERS", "SYSTEMS", "DECISIONS", "EXCEPTIONS", "HANDOFFS"]:
        assert dim in DIMENSIONS


# ---------------------------------------------------------------------------
# Node unit tests
# ---------------------------------------------------------------------------

def test_load_context_no_endpoints(sample_state):
    """load_context returns empty string gracefully when no KA/warehouse configured."""
    with patch("agents.interview_agent._build_client") as mock_client:
        mock_client.side_effect = Exception("No auth")
        from agents.interview_agent import load_context

        result = load_context(sample_state)
        assert "partial_context" in result
        assert isinstance(result["partial_context"], str)


@patch("agents.interview_agent._llm")
def test_check_dimensions_parses_json(mock_llm, state_with_history):
    mock_llm.return_value = '{"covered": ["TRIGGER", "STEPS"], "missing": ["OWNERS", "SYSTEMS", "DECISIONS", "EXCEPTIONS", "HANDOFFS"]}'
    from agents.interview_agent import check_dimensions

    result = check_dimensions(state_with_history)
    assert "TRIGGER" in result["dimensions_covered"]
    assert "STEPS" in result["dimensions_covered"]
    assert len(result["dimensions_covered"]) == 2


@patch("agents.interview_agent._llm")
def test_check_dimensions_handles_invalid_json(mock_llm, state_with_history):
    mock_llm.return_value = "not valid json"
    from agents.interview_agent import check_dimensions

    result = check_dimensions(state_with_history)
    # Should return existing state without crashing
    assert "dimensions_covered" in result


@patch("agents.interview_agent._llm")
def test_generate_question_returns_message(mock_llm, sample_state):
    mock_llm.return_value = "What triggers the Meter Connection process?"
    from agents.interview_agent import generate_question

    result = generate_question(sample_state)
    assert "messages" in result
    assert len(result["messages"]) == 1
    assert result["messages"][0]["role"] == "assistant"
    assert result["messages"][0]["content"] == "What triggers the Meter Connection process?"


@patch("agents.interview_agent._llm")
def test_detect_vagueness_vague_answer(mock_llm, state_with_history):
    mock_llm.return_value = '{"is_vague": true, "reason": "no specific system named"}'
    state_with_history["messages"].append({
        "role": "user",
        "content": "It just happens automatically somehow."
    })
    from agents.interview_agent import detect_vagueness

    result = detect_vagueness(state_with_history)
    assert result.get("_vague") is True


@patch("agents.interview_agent._llm")
def test_detect_vagueness_clear_answer(mock_llm, state_with_history):
    mock_llm.return_value = '{"is_vague": false, "reason": ""}'
    state_with_history["messages"].append({
        "role": "user",
        "content": "The field technician receives the work order in Maximo and checks the meter board compliance with AS3000."
    })
    from agents.interview_agent import detect_vagueness

    result = detect_vagueness(state_with_history)
    assert result.get("_vague") is False


@patch("agents.interview_agent._llm")
def test_probe_generates_question(mock_llm, state_with_history):
    mock_llm.return_value = "Can you be more specific about which system is used?"
    state_with_history["messages"].append({"role": "user", "content": "It happens automatically."})
    from agents.interview_agent import probe

    result = probe(state_with_history)
    assert "messages" in result
    assert "specific" in result["messages"][0]["content"].lower()


@patch("agents.interview_agent._llm")
def test_generate_summary_includes_dimensions(mock_llm, state_with_history):
    mock_llm.return_value = (
        "1. TRIGGER: Customer submits a new connection request.\n"
        "2. STEPS: ...\n3. OWNERS: ...\n4. SYSTEMS: ...\n"
        "5. DECISIONS: ...\n6. EXCEPTIONS: ...\n7. HANDOFFS: ...\n"
        "Does this accurately capture the Meter Connection process?"
    )
    from agents.interview_agent import generate_summary

    result = generate_summary(state_with_history)
    assert "TRIGGER" in result["messages"][0]["content"]


# ---------------------------------------------------------------------------
# Routing tests
# ---------------------------------------------------------------------------

def test_route_after_check_all_covered(fully_covered_state):
    from agents.interview_agent import _route_after_check

    assert _route_after_check(fully_covered_state) == "generate_summary"


def test_route_after_check_gaps_remain(sample_state):
    from agents.interview_agent import _route_after_check

    sample_state["dimensions_covered"] = ["TRIGGER"]
    assert _route_after_check(sample_state) == "generate_question"


def test_route_after_vagueness_vague(sample_state):
    from agents.interview_agent import _route_after_vagueness

    sample_state["_vague"] = True
    assert _route_after_vagueness(sample_state) == "probe"


def test_route_after_vagueness_clear(sample_state):
    from agents.interview_agent import _route_after_vagueness

    sample_state["_vague"] = False
    assert _route_after_vagueness(sample_state) == "check_dimensions"


def test_route_after_summary_confirmed(sample_state):
    from agents.interview_agent import _route_after_summary

    sample_state["messages"] = [{"role": "user", "content": "Yes, that looks correct."}]
    assert _route_after_summary(sample_state) == "end_interview"


def test_route_after_summary_not_confirmed(sample_state):
    from agents.interview_agent import _route_after_summary

    sample_state["messages"] = [{"role": "user", "content": "Actually step 3 is wrong."}]
    assert _route_after_summary(sample_state) == "generate_summary"


# ---------------------------------------------------------------------------
# End interview
# ---------------------------------------------------------------------------

@patch("agents.interview_agent.WorkspaceClient")
def test_end_interview_sets_complete(mock_wc, sample_state):
    mock_wc.return_value.statement_execution.execute_statement.return_value = MagicMock()
    from agents.interview_agent import end_interview

    result = end_interview(sample_state)
    assert result["interview_complete"] is True
    assert "[INTERVIEW_COMPLETE]" in result["messages"][0]["content"]
