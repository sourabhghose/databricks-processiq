"""
interview_agent.py
==================
LangGraph interview agent that conducts structured SME interviews, augmented
with Agent Bricks KA for context retrieval.

Graph flow
----------
load_context → check_dimensions
                  ├─ all 7 covered → generate_summary → [human confirm] → end_interview
                  └─ gaps remain   → generate_question → [human input]
                                         → detect_vagueness
                                              ├─ vague → probe → [human input] → detect_vagueness
                                              └─ clear → check_dimensions

Deployment
----------
Run the bottom section once to:
  1. Register the MLflow pyfunc model to Unity Catalog
  2. Deploy a Model Serving endpoint "process-interview-agent"

Local usage
-----------
  export DATABRICKS_CONFIG_PROFILE=fe-vm-ausnet-process-intel
  export SERVING_ENDPOINT_NAME=claude-sonnet-4-5
  export KA_ENDPOINT_NAME=<ka-endpoint>
  export CATALOG=ausnet_process_intel_catalog
  export SQL_WAREHOUSE_ID=6a5047272445b0c3
  python agents/interview_agent.py
"""

import json
import logging
import os
import sys
from typing import Annotated, Any

import mlflow
import mlflow.pyfunc
from databricks.sdk.core import Config
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from openai import OpenAI
from typing_extensions import TypedDict

logger = logging.getLogger(__name__)

DIMENSIONS = ["TRIGGER", "STEPS", "OWNERS", "SYSTEMS", "DECISIONS", "EXCEPTIONS", "HANDOFFS"]

# ---------------------------------------------------------------------------
# Auth helper (same pattern as backend/services/__init__.py)
# ---------------------------------------------------------------------------

def _build_client() -> OpenAI:
    cfg = Config()
    token = cfg.authenticate().get("Authorization", "").removeprefix("Bearer ")
    host = cfg.host.rstrip("/")
    return OpenAI(base_url=f"{host}/serving-endpoints", api_key=token)


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------

class InterviewState(TypedDict):
    messages: Annotated[list, add_messages]
    process_name: str
    sme_name: str
    sme_email: str
    sme_role: str
    dimensions_covered: list          # subset of DIMENSIONS
    partial_context: str              # merged KA + structured steps context
    retrieved_sources: list           # source docs cited by KA
    interview_complete: bool
    followup_mode: bool
    followup_context: str


# ---------------------------------------------------------------------------
# Node implementations
# ---------------------------------------------------------------------------

def _llm(messages: list, system: str = "", temperature: float = 0.3,
          max_tokens: int = 1024) -> str:
    client = _build_client()
    endpoint = os.environ.get("SERVING_ENDPOINT_NAME", "claude-sonnet-4-5")
    msgs = []
    if system:
        msgs.append({"role": "system", "content": system})
    msgs.extend(messages)
    response = client.chat.completions.create(
        model=endpoint,
        messages=msgs,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content or ""


def load_context(state: InterviewState) -> dict:
    """Fetch existing process knowledge from KA and structured steps."""
    process_name = state["process_name"]
    context_parts = []

    # 1 — Query Agent Bricks KA
    ka_endpoint = os.environ.get("KA_ENDPOINT_NAME", "")
    if ka_endpoint:
        try:
            client = _build_client()
            resp = client.chat.completions.create(
                model=ka_endpoint,
                messages=[{
                    "role": "user",
                    "content": (
                        f"What do we know about the {process_name} process? "
                        "List all documented steps, owners, systems, decision points, and handoffs."
                    ),
                }],
                max_tokens=1024,
                temperature=0.1,
            )
            ka_text = resp.choices[0].message.content or ""
            if ka_text and "not found" not in ka_text.lower():
                context_parts.append(f"FROM KNOWLEDGE BASE:\n{ka_text}")
        except Exception as e:
            logger.warning("KA query failed: %s", e)

    # 2 — Query structured.steps via Statement Execution API
    try:
        from databricks.sdk import WorkspaceClient
        from databricks.sdk.service.sql import StatementState

        w = WorkspaceClient()
        catalog = os.environ.get("CATALOG", "ausnet_process_intel_catalog")
        warehouse_id = os.environ.get("SQL_WAREHOUSE_ID", "")
        sql = f"""
            SELECT step_number, step_description, step_owner, system_used,
                   is_decision_point, exception_path, handoff_to, confidence
            FROM {catalog}.structured.steps
            WHERE process_name = '{process_name}'
            ORDER BY step_number
        """
        stmt = w.statement_execution.execute_statement(
            warehouse_id=warehouse_id,
            statement=sql,
            wait_timeout="30s",
        )
        if stmt.status and stmt.status.state == StatementState.SUCCEEDED:
            cols = [c.name for c in (stmt.manifest.schema.columns or [])]
            rows = stmt.result.data_array or []
            if rows:
                lines = ["FROM STRUCTURED STEPS:"]
                for row in rows:
                    d = dict(zip(cols, row))
                    lines.append(
                        f"  Step {d.get('step_number')}: {d.get('step_description')} "
                        f"[owner: {d.get('step_owner')}, system: {d.get('system_used')}, "
                        f"confidence: {d.get('confidence')}]"
                    )
                context_parts.append("\n".join(lines))
    except Exception as e:
        logger.warning("Structured steps query failed: %s", e)

    partial_context = "\n\n".join(context_parts) if context_parts else ""
    return {
        "partial_context": partial_context,
        "retrieved_sources": [],
        "dimensions_covered": [],
    }


def check_dimensions(state: InterviewState) -> dict:
    """Evaluate which of the 7 dimensions have been covered."""
    if not state["messages"]:
        return {"dimensions_covered": []}

    history = "\n".join(
        f"{m['role'].upper()}: {m['content']}"
        for m in state["messages"]
        if isinstance(m, dict)
    )
    system = (
        "You analyse interview transcripts for process documentation completeness. "
        "Return ONLY valid JSON, no markdown fences."
    )
    prompt = f"""Given this interview transcript, which of the 7 dimensions have been
FULLY covered (sufficient detail, not vague)?

Dimensions: {DIMENSIONS}

Transcript:
{history}

Return JSON: {{"covered": ["DIM1", ...], "missing": ["DIM2", ...]}}"""

    try:
        result = _llm([{"role": "user", "content": prompt}], system=system,
                       temperature=0.1, max_tokens=256)
        parsed = json.loads(result.strip())
        return {"dimensions_covered": parsed.get("covered", [])}
    except Exception as e:
        logger.warning("check_dimensions parse error: %s", e)
        return {"dimensions_covered": state.get("dimensions_covered", [])}


def generate_question(state: InterviewState) -> dict:
    """Generate the next single interview question."""
    covered = state.get("dimensions_covered", [])
    missing = [d for d in DIMENSIONS if d not in covered]
    next_dim = missing[0] if missing else DIMENSIONS[0]

    partial = state.get("partial_context", "")
    context_block = f"\nEXISTING KNOWLEDGE (do NOT re-ask):\n{partial}\n" if partial else ""

    history = [m for m in state["messages"] if isinstance(m, dict)]

    followup_block = ""
    if state.get("followup_mode") and state.get("followup_context"):
        followup_block = (
            f"\nThis is a FOLLOW-UP interview. Context:\n{state['followup_context']}\n"
            "Focus specifically on the gaps described above.\n"
        )

    system = f"""You are a process documentation specialist conducting an interview with
{state['sme_name']} ({state['sme_role']}) at AusNet, an Australian energy utility.
You are documenting the '{state['process_name']}' process.
{context_block}{followup_block}
Rules:
- Ask ONE question at a time
- Acknowledge the previous answer briefly before asking the next question
- Probe for specifics: who, what system, what happens if it fails
- Always ask whether a step is field-based or office-based
- Always ask which system of record is used
- Probe for regulatory/compliance checkpoints
- Be warm, professional, conversational — not robotic

You need to cover: {next_dim} (remaining: {missing})"""

    response_text = _llm(history, system=system, temperature=0.4, max_tokens=512)
    return {"messages": [{"role": "assistant", "content": response_text}]}


def detect_vagueness(state: InterviewState) -> dict:
    """Check if the last user message is vague or incomplete."""
    messages = [m for m in state["messages"] if isinstance(m, dict)]
    last_user = next(
        (m["content"] for m in reversed(messages) if m.get("role") == "user"), ""
    )
    if not last_user:
        return {}

    system = "You assess interview answers for completeness. Return ONLY valid JSON."
    prompt = f"""Is this interview answer vague, incomplete, or evasive?

Answer: "{last_user}"

Return JSON: {{"is_vague": true/false, "reason": "brief reason if vague"}}

An answer is vague if it uses phrases like:
- "it depends", "the usual way", "automatically", "someone handles it"
- gives no specific system name, person/team, or condition
- is fewer than 10 words with no real content"""

    try:
        result = _llm([{"role": "user", "content": prompt}], system=system,
                       temperature=0.1, max_tokens=128)
        parsed = json.loads(result.strip())
        return {"_vague": parsed.get("is_vague", False)}
    except Exception:
        return {"_vague": False}


def probe(state: InterviewState) -> dict:
    """Generate a targeted probing follow-up question."""
    messages = [m for m in state["messages"] if isinstance(m, dict)]
    last_user = next(
        (m["content"] for m in reversed(messages) if m.get("role") == "user"), ""
    )

    system = f"""You are interviewing {state['sme_name']} about the '{state['process_name']}' process.
The SME gave a vague answer. Ask ONE targeted probing question to get specifics.
Focus on: who exactly, which system, what triggers it, what happens on failure."""

    prompt = f'The SME said: "{last_user}"\nAsk a specific follow-up question to get more detail.'
    response_text = _llm(messages, system=system, temperature=0.4, max_tokens=256)
    return {"messages": [{"role": "assistant", "content": response_text}]}


def generate_summary(state: InterviewState) -> dict:
    """Generate the numbered structured summary across all 7 dimensions."""
    history = "\n".join(
        f"{m['role'].upper()}: {m['content']}"
        for m in state["messages"]
        if isinstance(m, dict)
    )

    system = f"""You are finalising a process documentation interview with {state['sme_name']}
about the '{state['process_name']}' process at AusNet."""

    prompt = f"""Based on this interview, write a numbered structured summary covering all 7 dimensions:
1. TRIGGER — what starts the process
2. STEPS — sequential steps from start to finish (number each one)
3. OWNERS — responsible person/team per step
4. SYSTEMS — IT systems/tools used per step
5. DECISIONS — branching decision points and conditions
6. EXCEPTIONS — failure paths and escalation routes
7. HANDOFFS — where the process ends and who receives the output

Then ask: "Does this accurately capture the {state['process_name']} process?
Please confirm or let me know what needs correcting."

Transcript:
{history}"""

    response_text = _llm([{"role": "user", "content": prompt}], system=system,
                           temperature=0.2, max_tokens=2048)
    return {"messages": [{"role": "assistant", "content": response_text}]}


def end_interview(state: InterviewState) -> dict:
    """Mark interview complete, write final turn to Delta."""
    session_id = state.get("_session_id", "unknown")
    process_name = state["process_name"]

    # Write completion marker to Delta
    try:
        from databricks.sdk import WorkspaceClient

        w = WorkspaceClient()
        catalog = os.environ.get("CATALOG", "ausnet_process_intel_catalog")
        warehouse_id = os.environ.get("SQL_WAREHOUSE_ID", "")
        w.statement_execution.execute_statement(
            warehouse_id=warehouse_id,
            statement=f"""
                UPDATE {catalog}.raw.interviews
                SET interview_complete = TRUE
                WHERE session_id = '{session_id}'
            """,
            wait_timeout="30s",
        )
    except Exception as e:
        logger.error("Failed to mark interview complete in Delta: %s", e)

    completion_msg = (
        f"Thank you, {state['sme_name']}! The {process_name} process has been fully documented. "
        "The information will be reviewed, structured into our knowledge base, and a gap analysis "
        "will be run shortly. You may receive a brief follow-up if any clarifications are needed.\n\n"
        "[INTERVIEW_COMPLETE]"
    )
    return {
        "interview_complete": True,
        "messages": [{"role": "assistant", "content": completion_msg}],
    }


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------

def _route_after_check(state: InterviewState) -> str:
    covered = state.get("dimensions_covered", [])
    if all(d in covered for d in DIMENSIONS):
        return "generate_summary"
    return "generate_question"


def _route_after_vagueness(state: InterviewState) -> str:
    return "probe" if state.get("_vague") else "check_dimensions"


def _route_after_summary(state: InterviewState) -> str:
    """After summary: check if human confirmed; if so end, else wait."""
    messages = [m for m in state["messages"] if isinstance(m, dict)]
    last_user = next(
        (m["content"] for m in reversed(messages) if m.get("role") == "user"), ""
    ).lower()
    confirm_words = ("yes", "correct", "that's right", "confirmed", "looks good",
                     "accurate", "approved", "perfect")
    if any(w in last_user for w in confirm_words):
        return "end_interview"
    return "generate_summary"


# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

def build_graph() -> StateGraph:
    builder = StateGraph(InterviewState)

    builder.add_node("load_context", load_context)
    builder.add_node("check_dimensions", check_dimensions)
    builder.add_node("generate_question", generate_question)
    builder.add_node("detect_vagueness", detect_vagueness)
    builder.add_node("probe", probe)
    builder.add_node("generate_summary", generate_summary)
    builder.add_node("end_interview", end_interview)

    builder.add_edge(START, "load_context")
    builder.add_edge("load_context", "check_dimensions")
    builder.add_conditional_edges("check_dimensions", _route_after_check,
                                   {"generate_summary": "generate_summary",
                                    "generate_question": "generate_question"})
    # After generate_question: wait for human input (interrupt_before handled by checkpointer)
    builder.add_edge("generate_question", "detect_vagueness")
    builder.add_conditional_edges("detect_vagueness", _route_after_vagueness,
                                   {"probe": "probe",
                                    "check_dimensions": "check_dimensions"})
    builder.add_edge("probe", "detect_vagueness")
    builder.add_conditional_edges("generate_summary", _route_after_summary,
                                   {"end_interview": "end_interview",
                                    "generate_summary": "generate_summary"})
    builder.add_edge("end_interview", END)

    return builder


# ---------------------------------------------------------------------------
# MLflow pyfunc wrapper for Model Serving deployment
# ---------------------------------------------------------------------------

class InterviewAgentModel(mlflow.pyfunc.PythonModel):
    """
    MLflow pyfunc wrapper exposing the LangGraph interview agent as a
    Model Serving endpoint with an OpenAI-compatible chat completion interface.

    Input:  {"messages": [{"role": ..., "content": ...}],
             "process_name": str, "sme_name": str, "sme_email": str,
             "sme_role": str, "session_id": str,
             "followup_mode": bool, "followup_context": str}
    Output: {"choices": [{"message": {"role": "assistant", "content": str}}]}
    """

    def load_context(self, context: mlflow.pyfunc.PythonModelContext):
        builder = build_graph()
        self.graph = builder.compile(checkpointer=MemorySaver(),
                                     interrupt_before=["generate_question",
                                                       "generate_summary"])

    def predict(self, context: mlflow.pyfunc.PythonModelContext,
                model_input: dict) -> dict:
        session_id = model_input.get("session_id", "default")
        config = {"configurable": {"thread_id": session_id}}

        initial_state = {
            "messages": model_input.get("messages", []),
            "process_name": model_input.get("process_name", "Unknown Process"),
            "sme_name": model_input.get("sme_name", ""),
            "sme_email": model_input.get("sme_email", ""),
            "sme_role": model_input.get("sme_role", ""),
            "dimensions_covered": [],
            "partial_context": "",
            "retrieved_sources": [],
            "interview_complete": False,
            "followup_mode": model_input.get("followup_mode", False),
            "followup_context": model_input.get("followup_context", ""),
            "_session_id": session_id,
        }

        result = self.graph.invoke(initial_state, config=config)
        messages = result.get("messages", [])
        last_assistant = next(
            (m["content"] for m in reversed(messages)
             if isinstance(m, dict) and m.get("role") == "assistant"),
            ""
        )
        return {
            "choices": [{"message": {"role": "assistant", "content": last_assistant}}],
            "interview_complete": result.get("interview_complete", False),
            "dimensions_covered": result.get("dimensions_covered", []),
        }

    def predict_stream(self, context: mlflow.pyfunc.PythonModelContext,
                       model_input: dict):
        """Streaming variant — yields text chunks."""
        result = self.predict(context, model_input)
        content = result["choices"][0]["message"]["content"]
        # Yield word-by-word for streaming effect
        words = content.split(" ")
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")


# ---------------------------------------------------------------------------
# Deployment helpers
# ---------------------------------------------------------------------------

def register_and_deploy():
    """
    Register the model to Unity Catalog and deploy to Model Serving.
    Run this once after setting up the workspace.
    """
    catalog = os.environ.get("CATALOG", "ausnet_process_intel_catalog")
    model_name = f"{catalog}.models.interview_agent"
    endpoint_name = "process-interview-agent"

    mlflow.set_registry_uri("databricks-uc")

    with mlflow.start_run():
        mlflow.pyfunc.log_model(
            artifact_path="interview_agent",
            python_model=InterviewAgentModel(),
            registered_model_name=model_name,
            pip_requirements=[
                "langgraph>=0.2",
                "openai>=1.30",
                "databricks-sdk>=0.28",
                "mlflow>=2.15",
            ],
        )

    print(f"Registered model: {model_name}")

    # Deploy to Model Serving
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.service.serving import (
        EndpointCoreConfigInput,
        ServedModelInput,
        ServedModelInputWorkloadSize,
    )

    w = WorkspaceClient()
    latest_version = w.registered_models.get_latest_versions(
        name=model_name, stages=["None"]
    )
    version = latest_version[0].version if latest_version else "1"

    try:
        w.serving_endpoints.create(
            name=endpoint_name,
            config=EndpointCoreConfigInput(
                served_models=[
                    ServedModelInput(
                        model_name=model_name,
                        model_version=version,
                        workload_size=ServedModelInputWorkloadSize.SMALL,
                        scale_to_zero_enabled=True,
                    )
                ]
            ),
        )
        print(f"Deploying endpoint: {endpoint_name}")
    except Exception as e:
        if "already exists" in str(e).lower():
            print(f"Endpoint {endpoint_name} already exists — update instead.")
        else:
            raise

    print(f"Endpoint URL: {os.environ.get('DATABRICKS_HOST', '')}/serving-endpoints/{endpoint_name}")


if __name__ == "__main__":
    if "--deploy" in sys.argv:
        register_and_deploy()
    else:
        # Quick smoke test
        print("Building graph …")
        g = build_graph().compile(checkpointer=MemorySaver())
        print("Graph compiled OK.")
        print("Run with --deploy to register and deploy to Model Serving.")
