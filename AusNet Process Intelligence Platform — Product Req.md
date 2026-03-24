# AusNet Process Intelligence Platform — Product Requirements Document

**Platform**: Azure Databricks
**Date**: March 2026
**Version**: 3.2 (Agent Bricks IE Integration)
**Author**: Beyza Yalavac

***

## 1. Problem Statement

AusNet's process knowledge lives in people's heads. Traditional process workshops are slow, expensive, and hard to schedule. Process establishment is the critical path for delivery and transformation. This platform replaces workshops with asynchronous, AI-driven SME interviews that capture, structure, govern, and visualise process knowledge — without adding headcount.

***

## 2. Solution Overview

A Databricks-native platform built on **Agent Bricks** where:

- A **LangGraph Interview Agent** interviews SMEs via a React web app (Databricks App), deployed as a Model Serving endpoint
- An **Agent Bricks Knowledge Assistant (KA)** indexes existing SOPs, documents, and prior interview summaries from a Unity Catalog Volume — provides managed RAG with automatic chunking, embedding, and retrieval
- An **Agent Bricks Genie Space** over `structured.steps` and `structured.followups` enables natural language SQL queries against all captured process data
- An **Agent Bricks Supervisor Agent (MAS)** orchestrates gap analysis by coordinating the KA (for SOP lookups), the Genie Space (for structured data queries), and the interview agent (for follow-up question generation) — replacing the need for additional workshops
- An **Agent Bricks Information Extraction** agent (Beta) auto-extracts structured process steps from completed interview transcripts into the `structured.steps` Delta table, with built-in evaluation via MLflow Agent Evaluation
- Process maps are auto-generated from structured data using a two-step approach (LLM graph structure + deterministic Mermaid rendering)
- All knowledge is governed in Unity Catalog and queryable via AI/BI Genie

***

## 3. Architecture

```
React Frontend (Vite + Tailwind)
        │
        │ HTTP / SSE
        ▼
FastAPI Backend (Databricks App)
        │
        ├── /api/interview ──────► LangGraph Interview Agent
        │                          (Model Serving endpoint)
        │                               │
        │                     ┌─────────┴──────────┐
        │                     │                    │
        │              KnowledgeService    Claude Sonnet 4.5
        │              (queries Agent     (External Model,
        │               Bricks KA          OpenAI-compatible)
        │               endpoint)
        │
        ├── /api/dashboard ──────► DeltaService
        │                          (SQL Statement Execution API)
        │
        ├── /api/supervisor ─────► Agent Bricks Supervisor Agent (MAS)
        │                          Orchestrates:
        │                          ├── KA (SOP/document lookups)
        │                          ├── Genie Space (structured data SQL)
        │                          └── Interview Agent (follow-up generation)
        │
        ├── /api/process-map ─────► ProcessMapService
        │                          (LLM → graph JSON → Mermaid)
        │
        ▼
Unity Catalog (Delta Tables + Volumes)
  ├── raw.interviews           (completed transcripts)
  ├── raw.documents            (Volume: SOPs, PDFs — KA source)
  ├── structured.steps         (LLM-extracted structured output)
  ├── structured.followups
  │
  Agent Bricks
  ├── KA: "AusNet Process Knowledge Base"
  │       (auto-indexes raw.documents Volume)
  ├── IE: "AusNet Process Step Extractor"
  │       (extracts structured steps from raw.interviews)
  ├── Genie Space: "Process Intelligence Explorer"
  │       (over structured.steps + structured.followups)
  └── MAS: "AusNet Process Gap Analyzer"
          (orchestrates KA + Genie + Interview Agent)
        │
        ├── Celonis (Delta Sharing connector)
        └── Extraction Pipeline
            (IE endpoint + Lakeflow Pipeline / cron job)
```


***

## 4. Tech Stack

| Layer | Technology |
| :-- | :-- |
| Runtime | Azure Databricks 15.4 LTS ML+ |
| Interview Agent | LangGraph ≥0.2, deployed to Model Serving |
| Knowledge Retrieval | **Agent Bricks Knowledge Assistant** (managed RAG over UC Volume) |
| Gap Analysis | **Agent Bricks Supervisor Agent** (MAS) orchestrating KA + Genie + Interview Agent |
| Structured Data Queries | **Agent Bricks Genie Space** over `structured.steps` + `structured.followups` |
| Information Extraction | **Agent Bricks Information Extraction** (managed structured extraction from unstructured text into Delta tables) |
| LLM | Claude Sonnet 4.5 via Databricks External Model (OpenAI-compatible API) |
| Frontend | React 18 + TypeScript + Tailwind CSS |
| Backend API | FastAPI + SSE streaming |
| Deployment | Databricks Apps |
| Data | Delta tables + Unity Catalog Volumes |
| Orchestration | Databricks Workflows |
| Process Visualisation | Mermaid.js (client-side) |
| Model Tracking | MLflow + UC Model Registry |


***

## 5. Environment Assumptions

- Unity Catalog enabled with Vector Search enabled
- A SQL Warehouse exists (ID passed via env var) — used for all Delta reads/writes via Statement Execution API
- Databricks Apps enabled
- **Agent Bricks** available in the workspace, including **Mosaic AI Agent Bricks Preview (Beta)** for Information Extraction (enable via Previews page)
- Databricks External Model endpoint named `claude-sonnet-4-5` configured pointing to Anthropic Claude Sonnet 4.5 (Anthropic API key is stored **on the endpoint configuration**, not injected into the app)
- Foundation Model endpoint `databricks-gte-large-en` available for embeddings (used by Agent Bricks KA, pre-provisioned in most workspaces)
- All app secrets injected via environment variables — nothing hardcoded

***

## 6. Directory Structure

```
process-intelligence/
├── setup/
│   ├── init_catalog.py
│   └── init_agent_bricks.py         # Creates KA, Genie Space, and Supervisor Agent (MAS)
├── agents/
│   ├── interview_agent.py
│   └── supervisor_agent.py          # Thin wrapper — queries Agent Bricks MAS endpoint
├── jobs/
│   └── extraction_job.py             # Agent Bricks IE extraction + supervisor pipeline
├── backend/
│   ├── main.py
│   ├── routers/
│   │   ├── interview.py
│   │   ├── dashboard.py
│   │   └── process_map.py
│   ├── services/
│   │   ├── agent_service.py
│   │   ├── delta_service.py
│   │   ├── knowledge_service.py      # Thin wrapper querying Agent Bricks KA endpoint
│   │   ├── supervisor_service.py
│   │   └── process_map_service.py
│   ├── models/
│   │   └── schemas.py
│   └── app.yaml
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── pages/
│       │   ├── InterviewPage.tsx
│       │   ├── DashboardPage.tsx
│       │   └── ProcessMapPage.tsx
│       ├── components/
│       │   ├── ChatWindow.tsx
│       │   ├── MessageBubble.tsx
│       │   ├── TypingIndicator.tsx
│       │   ├── ProcessHeader.tsx
│       │   ├── StatusBar.tsx
│       │   ├── StepsTable.tsx
│       │   ├── GapReport.tsx
│       │   ├── CoverageHeatmap.tsx
│       │   ├── ProcessMap.tsx
│       │   └── ProcessMapExportButton.tsx
│       ├── hooks/
│       │   ├── useInterview.ts
│       │   └── useDashboard.ts
│       └── types/
│           └── index.ts
├── prompts/
│   └── interview_system_prompt.txt
├── tests/
│   ├── test_interview_agent.py
│   ├── test_extraction_job.py
│   ├── test_knowledge_service.py     # NEW
│   └── test_api.py
├── requirements.txt
└── README.md
```


***

## 7. File-by-File Specifications


***

### `setup/init_catalog.py`

Run once before anything else. Creates all Unity Catalog objects using the `databricks-sdk` Statement Execution API (or can be run as a Databricks notebook using `spark.sql()`).

**Create:**

- Catalog: `process_intelligence`
- Schemas: `raw`, `structured`, `models`

**Table: `process_intelligence.raw.interviews`**

```
session_id         STRING
process_id         STRING        -- UUID, unique per process (avoids name collisions)
process_name       STRING
sme_email          STRING
sme_role           STRING
user_message       STRING
agent_message      STRING
timestamp          TIMESTAMP
interview_complete BOOLEAN DEFAULT FALSE
```

> **`process_id`**: A UUID assigned when a process is first created. Multiple interviews for the same process share the same `process_id`. This avoids collisions if two different processes happen to share the same name. The first interview for a new `process_name` generates a new UUID; subsequent interviews for the same `process_name` reuse the existing `process_id` (looked up via `get_distinct_processes()`).

Enable Change Data Feed: `TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')`

**Table: `process_intelligence.structured.steps`**

```
process_id            STRING        -- FK to interviews.process_id
process_name          STRING
step_number           INT
step_description      STRING
step_owner            STRING
step_type             STRING        -- enum: field, office, system-automated
system_used           STRING
is_decision_point     BOOLEAN
decision_condition    STRING
exception_path        STRING
handoff_to            STRING
regulatory_checkpoint BOOLEAN
confidence            STRING        -- enum: high, medium, low
source_sme_email      STRING
session_id            STRING
needs_followup        BOOLEAN
extracted_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
```

**Table: `process_intelligence.structured.followups`**

```
followup_id   STRING
session_id    STRING
process_id    STRING        -- FK to interviews.process_id
process_name  STRING
sme_email     STRING
gap_reason    STRING
followup_url  STRING
email_subject STRING
email_body    STRING
created_at    TIMESTAMP
status        STRING DEFAULT 'pending'
```

**Volume:**

- `process_intelligence.raw.documents` — for SOPs, PDFs, emails, existing process documents, and completed interview summaries. This is the source Volume for the Agent Bricks KA — all files uploaded here are automatically indexed.

***

### `setup/init_agent_bricks.py`

Run after `init_catalog.py`. Creates all four Agent Bricks components: Knowledge Assistant (KA), Information Extraction (IE), Genie Space, and Supervisor Agent (MAS).

> **Prerequisite**: Upload existing AusNet SOPs, policies, and process documents to the `process_intelligence.raw.documents` UC Volume before running this script. The KA will automatically chunk, embed, and index all files in the Volume.

**Step 1 — Create the Knowledge Assistant (KA):**

```python
# Uses the Agent Bricks manage_ka API
manage_ka(
    action="create_or_update",
    name="AusNet Process Knowledge Base",
    volume_path="/Volumes/process_intelligence/raw/documents",
    description="Answers questions about AusNet business processes using indexed SOPs, policies, emails, and prior interview summaries.",
    instructions="""You are a process knowledge assistant for AusNet, an Australian
    energy utility. Answer questions about documented business processes using only
    the provided context. If a process is not yet documented, say so clearly.
    Always cite the source document name. When asked for process steps, present
    them in numbered order with owners and systems where available."""
)
```

The KA automatically:
- Indexes all PDF/text files in the Volume
- Chunks documents and generates embeddings via `databricks-gte-large-en`
- Deploys a managed Model Serving endpoint for retrieval + synthesis
- Provisions in 2-5 minutes (status: `PROVISIONING` → `ONLINE`)

**Step 2 — Create the Information Extraction (IE) agent:**

> **Agent Bricks: Information Extraction** (Beta) transforms unstructured interview transcripts into structured rows in `structured.steps`. It deploys a managed endpoint that can be queried via `ai_query()` SQL function, Python API, or integrated into a Lakeflow pipeline for scheduled extraction.

Configuration (via Agent Bricks UI → Information Extraction → Build):

```
Name:            AusNet Process Step Extractor
Dataset location: process_intelligence.raw.interviews (table, column: transcript)
Model choice:    Optimize for Complexity
                 (interview transcripts require reasoning about step sequencing,
                  decision points, and regulatory nuances — not simple field extraction)
```

**Sample JSON output** (defines the extraction schema — Agent Bricks auto-infers initial fields from data, then refine to match this target):

```json
{
    "steps": [
        {
            "step_number": 1,
            "step_description": "Field technician receives work order via Maximo mobile app",
            "step_owner": "Field Operations Team",
            "step_type": "field",
            "system_used": "Maximo",
            "is_decision_point": false,
            "decision_condition": null,
            "exception_path": null,
            "handoff_to": "Planning Team",
            "regulatory_checkpoint": false,
            "confidence": "high",
            "needs_followup": false
        },
        {
            "step_number": 2,
            "step_description": "Technician assesses whether meter board is compliant with AS3000 standards",
            "step_owner": "Field Technician",
            "step_type": "field",
            "system_used": null,
            "is_decision_point": true,
            "decision_condition": "Board compliant vs non-compliant with AS3000",
            "exception_path": "If non-compliant, escalate to Customer Liaison for remediation notice",
            "handoff_to": null,
            "regulatory_checkpoint": true,
            "confidence": "medium",
            "needs_followup": true
        }
    ]
}
```

**IE instructions** (entered in the Instructions field during Step 2: Improve):

```
You are extracting structured process steps from SME interview transcripts for AusNet,
an Australian energy utility. Each transcript is a conversation between an interviewer
and a subject matter expert about a specific business process.

Rules:
- Extract EVERY distinct process step mentioned, numbered sequentially from 1
- Set confidence="low" and needs_followup=true for steps where the SME was vague or incomplete
- Use null for fields the SME did not discuss
- step_type must be one of: "field", "office", "system-automated", or null
- is_decision_point=true when the step involves a branching condition
- regulatory_checkpoint=true for any step involving compliance, safety, or regulatory review
- Preserve the SME's terminology for system names (SAP, GIS, Maximo, etc.)
```

**Build workflow:**

1. Create agent via UI with the configuration above
2. In the **Build** tab, review 5-10 sample extractions from real interview transcripts
3. Use **Fix it** feedback on any incorrect extractions to tune the agent
4. Refine Output Fields descriptions until extractions are accurate
5. Click **Use → Create ETL pipeline** to generate a Lakeflow pipeline that runs on schedule
6. Note the deployed endpoint name for the `IE_ENDPOINT_NAME` env var

The IE agent automatically:
- Deploys as a managed Model Serving endpoint
- Can be queried via `ai_query()` in SQL, Python API, or curl
- Supports built-in evaluation via MLflow Agent Evaluation (Quality tab)
- Has a 128k token max context length (sufficient for most interview transcripts)

**Step 3 — Create the Genie Space:**

```python
# Uses the Agent Bricks Genie Space API
create_or_update_genie(
    name="Process Intelligence Explorer",
    table_names=[
        "process_intelligence.structured.steps",
        "process_intelligence.structured.followups",
        "process_intelligence.raw.interviews"
    ],
    description="Explore captured process knowledge via natural language SQL queries. Ask about process steps, gaps, coverage, follow-ups, and interview history.",
    sample_questions=[
        "Which processes have the most low-confidence steps?",
        "Show me all steps where the system_used is SAP",
        "How many interviews are complete vs in progress?",
        "Which SMEs have contributed the most interviews?",
        "Find all steps that need follow-up for the Meter Connection process",
        "What is the average number of steps per process?",
        "Show all regulatory checkpoint steps across all processes"
    ]
)
```

**Step 4 — Create the Supervisor Agent (MAS) for Gap Analysis:**

```python
# Wait for KA endpoint to be ONLINE before creating MAS
ka_info = manage_ka(action="find_by_name", name="AusNet Process Knowledge Base")
# Poll ka_info until endpoint_status == "ONLINE"

genie_info = find_genie_by_name(name="Process Intelligence Explorer")

manage_mas(
    action="create_or_update",
    name="AusNet Process Gap Analyzer",
    agents=[
        {
            "name": "process_knowledge",
            "ka_tile_id": ka_info["tile_id"],
            "description": "Answers questions about documented processes from SOPs, policies, and prior interview summaries. Use to verify process steps, check if a gap is already documented in an SOP, and resolve conflicts between SME accounts by referencing authoritative source documents."
        },
        {
            "name": "structured_data",
            "genie_space_id": genie_info["genie_space_id"],
            "description": "Queries structured process data via SQL: extracted steps, confidence levels, gaps, follow-up status, interview history. Use to find steps with low confidence, missing owners, missing systems, null exception paths, conflicting descriptions across SMEs, or unresolved follow-ups."
        },
        {
            "name": "interview_agent",
            "endpoint_name": "process-interview-agent",
            "description": "Generates targeted follow-up interview questions for specific SMEs based on identified gaps. Produces warm, professional follow-up context describing exactly what information is needed and why."
        }
    ],
    description="Reviews captured process knowledge, identifies gaps and ambiguities in process definitions, resolves conflicts against SOPs, and generates targeted follow-up questions — replacing the need for additional workshops.",
    instructions="""
    When asked to analyze a process for gaps:
    1. Query structured_data: "Show all steps for {process_name} where needs_followup=true OR confidence IN ('low','medium') OR step_owner IS NULL OR system_used IS NULL OR exception_path IS NULL"
    2. For each gap, query process_knowledge: "According to our SOPs, what is the {step_description} step in the {process_name} process? Who owns it and what system is used?"
    3. If the SOP resolves the gap, report it as auto-resolved with the source citation
    4. For unresolved gaps, group by SME and use interview_agent to generate targeted follow-up questions

    When asked to detect conflicts:
    1. Query structured_data: "Find steps where the same process_name and step_number have different descriptions from different SMEs"
    2. For each conflict, query process_knowledge to determine the authoritative description
    3. If an SOP definitively describes the step, auto-resolve and cite the source
    4. For unresolved conflicts, generate follow-up questions asking the relevant SMEs to clarify

    Always return a structured summary:
    - Total gaps found
    - Auto-resolved (with source citations)
    - Unresolved (with follow-up questions per SME)
    """,
    examples=[
        {
            "question": "Analyze the Meter Connection process for gaps",
            "guideline": "First query structured_data for gaps, then check process_knowledge for SOP answers, then generate follow-ups for unresolved gaps"
        },
        {
            "question": "Are there any conflicts between SME accounts?",
            "guideline": "Query structured_data for conflicting step descriptions, then use process_knowledge to determine the authoritative version"
        },
        {
            "question": "What processes have the lowest coverage?",
            "guideline": "Query structured_data for processes with the most null fields and low-confidence steps"
        }
    ]
)
```

**Step 5 — Wait and verify:**

```python
# Poll all four endpoints until ONLINE (KA, IE, Genie, MAS)
# Print summary: KA tile_id, IE endpoint, Genie space_id, MAS tile_id, all endpoint statuses
# Store tile IDs / endpoint names as env vars or in a config table for the backend to reference
```

**Output environment variables** (to set in `app.yaml`):

```
KA_TILE_ID=<from manage_ka get>
KA_ENDPOINT_NAME=<from manage_ka get>
IE_ENDPOINT_NAME=<from IE agent page → See Agent status>
GENIE_SPACE_ID=<from find_genie_by_name>
MAS_TILE_ID=<from manage_mas get>
MAS_ENDPOINT_NAME=<from manage_mas get>
```

***

### `prompts/interview_system_prompt.txt`

Full system prompt for the interview agent. Must include:

**Goal statement**: Fully document one business process across 7 dimensions for AusNet, an Australian energy utility.

**7 Dimensions** (cover in order):

1. TRIGGER — what starts the process
2. STEPS — sequential steps from start to finish
3. OWNERS — responsible person/team per step
4. SYSTEMS — IT systems/tools used per step (SAP, GIS, Maximo, etc.)
5. DECISIONS — branching decision points and conditions
6. EXCEPTIONS — failure paths and escalation routes
7. HANDOFFS — where the process ends and who receives the output

**Existing knowledge context**: The system prompt includes a `{partial_context}` block populated by querying the Agent Bricks KA endpoint at runtime. The prompt instructs the agent: *"The following is what we already know about this process from existing documents and prior interviews. Do not re-ask for information already captured here. Focus your questions on filling gaps."*

**Conversation rules:**

- Ask ONE question at a time — never list multiple questions in one message
- Acknowledge the answer briefly before asking the next question
- Probe immediately if the answer is vague (e.g. "it depends", "the usual way", "automatically")
- Always ask if a step is field-based or office-based
- Always ask which system of record is used at each step
- Always probe for regulatory or compliance checkpoints
- Never skip a dimension even if partially covered

**Completion rule**: When all 7 dimensions are covered, present a numbered structured summary and ask the SME to confirm. When confirmed, output the exact token `[INTERVIEW_COMPLETE]` on a new line at the end of the message.

**Tone**: Warm, professional, conversational — not robotic or clinical.

**Template variables**: `{process_name}`, `{sme_name}`, `{sme_role}`, `{partial_context}` — injected at runtime by `agent_service.py` using the Agent Bricks KA query result.

***

### `backend/services/knowledge_service.py`

Thin wrapper that queries the **Agent Bricks Knowledge Assistant** endpoint. The KA handles all RAG complexity (chunking, embedding, retrieval, synthesis) — this service just calls the deployed endpoint.

> **Key simplification**: The custom Vector Search setup, manual chunking, `document_chunks` table, and `init_vector_search.py` are all replaced by the managed KA. Documents uploaded to the UC Volume are automatically indexed by the KA. This service is now ~50 lines instead of ~200.

```python
from openai import OpenAI

class KnowledgeService:
    def __init__(self):
        self.client = OpenAI(
            base_url=f"{os.environ['DATABRICKS_HOST']}/serving-endpoints/v1",
            api_key=os.environ["DATABRICKS_TOKEN"]
        )
        self.ka_endpoint = os.environ["KA_ENDPOINT_NAME"]

    def retrieve_context_for_process(self, process_name: str, query: str = None) -> str:
        """
        Queries the Agent Bricks KA endpoint for process knowledge.
        The KA handles retrieval + synthesis internally.

        Returns the KA's answer as a formatted context string for
        system prompt injection, or "No prior documentation found."
        """
        if query is None:
            query = f"What do we know about the {process_name} process? List all documented steps, owners, systems, decision points, and handoffs."

        response = self.client.chat.completions.create(
            model=self.ka_endpoint,
            messages=[{"role": "user", "content": query}],
            max_tokens=1024,
            temperature=0.1
        )
        answer = response.choices[0].message.content
        if not answer or "not found" in answer.lower():
            return "No prior documentation found for this process."
        return f"EXISTING KNOWLEDGE (from Agent Bricks KA):\n{answer}\n---"

    def answer_process_question(self, question: str, process_name: str = None) -> dict:
        """
        Direct KA query for the dashboard knowledge tab.
        Returns {"answer": str, "sources": list[str]}
        """
        full_query = question
        if process_name:
            full_query = f"Regarding the {process_name} process: {question}"

        response = self.client.chat.completions.create(
            model=self.ka_endpoint,
            messages=[{"role": "user", "content": full_query}],
            max_tokens=1024,
            temperature=0.2
        )
        return {
            "answer": response.choices[0].message.content,
            "sources": []  # KA endpoint includes sources in the answer text
        }

    def ingest_completed_interview(self, session_id: str, process_name: str,
                                    summary: str) -> None:
        """
        Called by extraction_job.py after extraction. Writes the interview
        summary as a text file to the raw.documents Volume so the KA
        automatically indexes it on next sync.

        File written: /Volumes/process_intelligence/raw/documents/{process_name}_interview_{session_id}.txt
        """
        # Write summary text file to UC Volume via databricks-sdk
        # The KA will pick it up on next index refresh

    def get_ka_status(self) -> dict:
        """
        Queries the KA tile for endpoint status, knowledge source count.
        Uses manage_ka(action="get", tile_id=...) or the serving endpoint API.
        """
```


***

### `agents/interview_agent.py`

LangGraph agent conducting structured SME interviews, augmented with Agent Bricks KA for context retrieval.

**LLM setup**: Databricks External Model endpoints expose an **OpenAI-compatible API**. Use the `openai` Python SDK:

- `base_url = f"{DATABRICKS_HOST}/serving-endpoints/v1"`
- `api_key = DATABRICKS_TOKEN` (Databricks PAT or OAuth token — NOT the Anthropic key)
- `model = "claude-sonnet-4-5"` (the External Model endpoint name)

```python
from openai import OpenAI
client = OpenAI(
    base_url=f"{os.environ['DATABRICKS_HOST']}/serving-endpoints/v1",
    api_key=os.environ["DATABRICKS_TOKEN"]
)
```

> **Why OpenAI SDK, not Anthropic SDK?** Databricks External Model endpoints proxy requests through an OpenAI-compatible API layer regardless of the underlying provider. The `anthropic` SDK sends requests in Anthropic's native format which the endpoint does not accept. All LLM calls in this project MUST use the `openai` SDK or `databricks-sdk` serving client.

**State schema:**

```python
class InterviewState(TypedDict):
    messages: Annotated[list, add_messages]
    process_name: str
    sme_email: str
    sme_role: str
    sme_name: str
    dimensions_covered: list
    partial_context: str       # populated by KnowledgeService (Agent Bricks KA)
    retrieved_sources: list    # source documents used in context
    interview_complete: bool
    followup_mode: bool
    followup_context: str
```

**Graph nodes:**


| Node | Description |
| :-- | :-- |
| `load_context` | Calls `KnowledgeService.retrieve_context_for_process()` — queries the Agent Bricks KA endpoint for existing knowledge about the process (SOPs, prior interview summaries). Also queries `structured.steps` via Statement Execution API for any previously extracted structured data. Merges both into `partial_context`. |
| `check_dimensions` | LLM call: evaluates conversation history, returns `{"covered": [...], "missing": [...]}` for 7 dimensions |
| `generate_question` | LLM call: produces next single interview question targeting next uncovered dimension, informed by `partial_context` to avoid re-asking known information |
| `detect_vagueness` | LLM call: returns `{"is_vague": bool, "reason": str}` |
| `probe` | LLM call: generates targeted follow-up probing question |
| `generate_summary` | LLM call: produces numbered structured summary across all 7 dimensions |
| `end_interview` | Sets `interview_complete = True`, writes final state to Delta via Statement Execution API. The Agent Bricks Information Extraction pipeline will auto-extract structured steps. The extraction job also writes the interview summary to the UC Volume so the KA indexes it for future interviews. |

**Conditional edges:**

- `load_context` → `check_dimensions` (always, on session start)
- `check_dimensions` → `generate_summary` if all 7 covered, else → `generate_question`
- `generate_question` → waits for human input (`interrupt_before` pattern)
- After human input → `detect_vagueness`
- `detect_vagueness` → `probe` if vague, else → `check_dimensions`
- `generate_summary` → waits for confirmation → `end_interview`

**MLflow wrapper**: Wrap compiled graph in `mlflow.pyfunc` class with `predict()` and `predict_stream()` using OpenAI-compatible chat completion format.

**Deployment code** (bottom of file):

- Register to `process_intelligence.models.interview_agent`
- Deploy to endpoint `process-interview-agent`

***

### `jobs/extraction_job.py`

Scheduled Databricks Workflow that orchestrates the end-to-end pipeline: (1) reconstruct transcripts from completed interviews, (2) extract structured process steps via the **Agent Bricks Information Extraction** endpoint, (3) ingest interview summaries into the KA Volume, and (4) trigger gap analysis via the MAS.

> **Agent Bricks IE replaces custom LLM extraction.** The IE agent was created and tuned in `init_agent_bricks.py` (Step 2). Its extraction schema, instructions, and quality were refined via the Agent Bricks Build UI with human feedback. This job simply queries the deployed IE endpoint — no extraction prompt, JSON schema, or parsing logic needed in application code.

**Querying the IE endpoint — two options:**

*Option A — SQL via `ai_query()` (preferred for batch):*

```sql
SELECT
    i.session_id,
    i.process_id,
    i.process_name,
    i.sme_email,
    ai_query(
        'ausnet-process-step-extractor',   -- IE endpoint name
        i.transcript
    ) AS extracted
FROM process_intelligence.raw.interviews i
LEFT ANTI JOIN process_intelligence.structured.steps s
    ON i.session_id = s.session_id
WHERE i.interview_complete = TRUE
```

`ai_query()` returns the structured JSON defined during IE agent configuration (the same schema from `init_agent_bricks.py` Step 2). Each row's `extracted` column contains the full `{"steps": [...]}` JSON matching the `structured.steps` table schema.

*Option B — Python API (for row-level control and error handling):*

```python
from openai import OpenAI

client = OpenAI(
    base_url=f"{os.environ['DATABRICKS_HOST']}/serving-endpoints/v1",
    api_key=os.environ["DATABRICKS_TOKEN"]
)

response = client.chat.completions.create(
    model=os.environ["IE_ENDPOINT_NAME"],    # "ausnet-process-step-extractor"
    messages=[{"role": "user", "content": transcript}]
)
extracted = json.loads(response.choices[0].message.content)
```

No system prompt or `response_format` needed — the IE agent already has the extraction schema and instructions baked in from the Agent Bricks configuration.

**Job logic:**

1. **Find unprocessed sessions**: anti-join `raw.interviews` (`interview_complete=TRUE`) against `structured.steps` on `session_id` (via SQL Statement Execution API)
2. **Per unprocessed session** (using Python API for error handling per session):
    - Reconstruct transcript: interleave user/agent turns ordered by timestamp, prefixed `"SME:"` / `"Agent:"`
    - Query the IE endpoint with the transcript (Python API call above)
    - Parse the returned JSON `{"steps": [...]}` — the IE agent returns well-formed JSON matching the configured schema
    - Append metadata: `session_id`, `process_id`, `source_sme_email`, `process_name`, `extracted_at`
    - Write rows to `structured.steps` via `INSERT INTO` (Statement Execution API)
    - Call `KnowledgeService.ingest_completed_interview(session_id, process_name, summary)` to write interview summary to the UC Volume (KA auto-indexes it on next sync)
3. **Run supervisor pipeline**: after all sessions extracted, call `SupervisorService.run_full_supervisor(app_base_url)` which queries the Agent Bricks MAS endpoint to detect gaps, resolve conflicts against SOPs, and generate follow-ups
4. **Log summary**: sessions processed, steps extracted, `needs_followup=True` count, follow-ups generated

**Alternative: Lakeflow pipeline (instead of cron job):**

The IE agent's **Use → Create ETL pipeline** option generates a Lakeflow Spark Declarative Pipeline that:
- Monitors `raw.interviews` for new completed interviews (streaming table)
- Applies `ai_query()` to extract structured steps
- Writes to `structured.steps` as a streaming table with incremental processing
- Runs on a schedule or triggered by new data

This is the recommended production approach — the Lakeflow pipeline handles retries, checkpointing, and incremental processing automatically. The Python job above is useful for development and manual triggers.

**Schedule**: Databricks Workflow, cron `0/30 * * * *` (every 30 minutes) — or replaced by the Lakeflow pipeline trigger.

**Error handling**: If IE extraction fails for a session, log the error with session_id and continue to the next session. The supervisor step runs even if some sessions failed extraction.

***

### `agents/supervisor_agent.py`

**This is now a thin wrapper around the Agent Bricks Supervisor Agent (MAS).** The custom LangGraph supervisor with three hand-built sub-agents is replaced by the managed MAS endpoint created in `init_agent_bricks.py`.

The MAS orchestrates three Agent Bricks sub-agents:

| Sub-Agent | Type | Role |
| :-- | :-- | :-- |
| `process_knowledge` | KA (tile) | Looks up SOPs and prior interview summaries to verify steps and resolve conflicts |
| `structured_data` | Genie Space | Queries `structured.steps` and `structured.followups` via natural language SQL to find gaps, conflicts, low-confidence steps |
| `interview_agent` | Model Serving endpoint | Generates targeted follow-up interview questions for specific SMEs |

**How it works:**

When the MAS receives a query like *"Analyze the Meter Connection process for gaps"*, it:

1. Routes to `structured_data` (Genie Space) to find all steps with `needs_followup=TRUE`, low confidence, null owners/systems/exceptions
2. Routes to `process_knowledge` (KA) to check if the gaps can be resolved by existing SOPs
3. For unresolved gaps, routes to `interview_agent` to generate targeted follow-up questions
4. Returns a structured summary with gaps found, auto-resolved, and follow-ups generated

**Wrapper code:**

```python
from openai import OpenAI

class SupervisorAgent:
    def __init__(self):
        self.client = OpenAI(
            base_url=f"{os.environ['DATABRICKS_HOST']}/serving-endpoints/v1",
            api_key=os.environ["DATABRICKS_TOKEN"]
        )
        self.mas_endpoint = os.environ["MAS_ENDPOINT_NAME"]

    def run_gap_analysis(self, process_name: str) -> dict:
        """Queries the MAS endpoint to analyze a specific process for gaps."""
        response = self.client.chat.completions.create(
            model=self.mas_endpoint,
            messages=[{
                "role": "user",
                "content": f"Analyze the {process_name} process for gaps. "
                           f"Find all steps with low confidence, missing owners, "
                           f"missing systems, or missing exception paths. "
                           f"Check SOPs for answers. Generate follow-ups for unresolved gaps."
            }],
            max_tokens=2048,
            temperature=0.2
        )
        return {"analysis": response.choices[0].message.content}

    def run_conflict_detection(self) -> dict:
        """Queries the MAS to detect and resolve conflicts across all processes."""
        response = self.client.chat.completions.create(
            model=self.mas_endpoint,
            messages=[{
                "role": "user",
                "content": "Detect conflicts across all processes. Find steps where "
                           "multiple SMEs gave different descriptions for the same step. "
                           "Check SOPs to resolve conflicts. Report unresolved ones."
            }],
            max_tokens=2048,
            temperature=0.2
        )
        return {"analysis": response.choices[0].message.content}

    def run_full_analysis(self, app_base_url: str) -> dict:
        """Runs complete gap + conflict analysis."""
        response = self.client.chat.completions.create(
            model=self.mas_endpoint,
            messages=[{
                "role": "user",
                "content": f"Run a complete gap analysis and conflict detection across "
                           f"all captured processes. For unresolved gaps, generate "
                           f"follow-up interview URLs using base URL: {app_base_url}. "
                           f"Return a structured summary."
            }],
            max_tokens=4096,
            temperature=0.2
        )
        return {"analysis": response.choices[0].message.content}
```

> **Why Agent Bricks MAS instead of custom LangGraph?** The MAS provides managed routing, automatic agent selection, and a deployed endpoint that can be called from both the extraction job and the dashboard. No custom orchestration code to maintain. The routing instructions in `init_agent_bricks.py` define the gap analysis workflow declaratively.

***

### `backend/models/schemas.py`

All Pydantic v2 models:

```python
# Requests
class StartInterviewRequest(BaseModel):
    process_name: str
    sme_name: str
    sme_email: str
    sme_role: str
    followup_mode: bool = False
    followup_context: str = ""
    prior_session_id: str = ""

class SendMessageRequest(BaseModel):
    session_id: str
    message: str
    process_name: str
    sme_email: str

class KnowledgeQueryRequest(BaseModel):
    question: str
    process_name: Optional[str] = None

class IngestDocumentRequest(BaseModel):
    file_path: str        # path within Unity Catalog Volume
    process_name: str
    doc_type: str         # sop, email, interview_summary, policy

# Responses
class InterviewSession(BaseModel):
    session_id: str
    process_name: str
    sme_email: str
    status: str           # "in_progress" | "complete"
    created_at: datetime
    step_count: int

class ProcessStep(BaseModel):
    process_name: str
    step_number: int
    step_description: str
    step_owner: Optional[str]
    step_type: Optional[str]
    system_used: Optional[str]
    is_decision_point: bool
    decision_condition: Optional[str]
    exception_path: Optional[str]
    handoff_to: Optional[str]
    regulatory_checkpoint: bool
    confidence: str
    needs_followup: bool
    source_sme_email: str

class GapRecord(BaseModel):
    process_name: str
    step_number: int
    step_description: str
    source_sme_email: str
    session_id: str
    gap_reason: str

class CoverageData(BaseModel):
    process_name: str
    dimension: str
    coverage: float       # 0.0, 0.5, or 1.0

class FollowUpRecord(BaseModel):
    followup_id: str
    process_name: str
    sme_email: str
    gap_reason: str
    followup_url: str
    status: str

class KnowledgeAnswer(BaseModel):
    answer: str
    sources: list[str]
    process_name: Optional[str]

class AgentBricksStatus(BaseModel):
    ka_endpoint_name: str
    ka_status: str             # "ONLINE" | "PROVISIONING" | "OFFLINE"
    ka_document_count: int
    ie_endpoint_name: str
    ie_status: str             # "ONLINE" | "PROVISIONING" | "OFFLINE"
    genie_space_id: str
    genie_status: str
    mas_endpoint_name: str
    mas_status: str
    mas_agents_count: int

class ProcessMapResponse(BaseModel):
    process_name: str
    mermaid: str
    node_count: int
    edge_count: int
    has_regulatory_steps: bool
    generated_at: str
```


***

### `backend/services/delta_service.py`

All Delta operations via the **Databricks SDK Statement Execution API** against the SQL Warehouse. This is the correct pattern for Databricks Apps — serverless, no running cluster required, uses the SQL Warehouse already configured in `SQL_WAREHOUSE_ID`.

> **Why not `databricks-connect`?** `databricks-connect` requires a running interactive cluster, which adds cost and startup latency. The SQL Statement Execution API uses the serverless SQL Warehouse, which is always available and pay-per-query. All reads use `SELECT` statements; all writes use `INSERT INTO` statements with parameterised values.

```python
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

class DeltaService:
    def __init__(self):
        self.w = WorkspaceClient()
        self.warehouse_id = os.environ["SQL_WAREHOUSE_ID"]
        self.catalog = os.environ.get("CATALOG", "process_intelligence")

    def _execute_sql(self, sql: str, params: list = None) -> list[dict]:
        """Execute SQL via Statement Execution API. Returns list of row dicts.
        Handles missing tables gracefully (returns empty list)."""
        # Uses: self.w.statement_execution.execute_statement(
        #     warehouse_id=self.warehouse_id,
        #     statement=sql,
        #     parameters=params,
        #     wait_timeout="30s"
        # )

    def write_interview_turn(self, session_id, process_name, sme_email,
                              sme_role, user_message, agent_message,
                              interview_complete=False) -> None

    def mark_interview_complete(self, session_id: str) -> None

    def get_sessions(self) -> list[dict]

    def get_steps(self, process_name: str = None,
                  confidence: str = None,
                  needs_followup_only: bool = False) -> list[dict]

    def get_steps_for_process_map(self, process_name: str) -> list[dict]

    def get_gaps(self) -> list[dict]

    def get_coverage_data(self) -> list[dict]
    # Computes dimension coverage heuristically from structured.steps fields
    # (see Coverage Heatmap Logic section below)

    def get_partial_context_structured(self, process_name: str) -> str

    def write_followups(self, followups: list[dict]) -> None

    def get_followups(self) -> list[dict]

    def get_distinct_processes(self) -> list[str]
```

All methods handle missing tables gracefully (return empty list/string on `TABLE_OR_VIEW_NOT_FOUND`). All writes use `INSERT INTO ... VALUES (...)` with parameterised values to prevent SQL injection.

***

### `backend/services/agent_service.py`

```python
class AgentService:
    def __init__(self, delta_service: DeltaService,
                 knowledge_service: KnowledgeService)

    async def start_interview(self, request: StartInterviewRequest) -> dict:
        # 1. Call KnowledgeService.retrieve_context_for_process() — queries
        #    Agent Bricks KA endpoint for existing process knowledge
        # 2. Also call delta_service.get_partial_context_structured() for any
        #    previously extracted structured steps
        # 3. Merge both into partial_context string
        # 4. Build system prompt with injected variables including partial_context
        # 5. Send opening message via OpenAI client → get first question
        # 6. Write opening agent turn to Delta
        # 7. Return {"session_id": str, "opening_message": str,
        #            "retrieved_sources": list[str]}

    async def stream_response(self, request: SendMessageRequest) -> AsyncGenerator[str, None]:
        # Retrieve conversation history from Delta (stateless pattern)
        # Reconstruct messages in OpenAI chat completion format
        # Call OpenAI client with stream=True (proxied to Claude via External Model)
        # For long conversations (>30 turns): summarise earlier turns into a
        #   condensed context block, keep only the last 10 turns verbatim,
        #   to stay within token limits (see Section 8 - Conversation Length Strategy)
        # Yield each text delta: f"data: {chunk}\n\n"
        # After streaming: write both turns to Delta (via BackgroundTasks, non-blocking)
        # If [INTERVIEW_COMPLETE]: mark complete, yield f"data: [INTERVIEW_COMPLETE]\n\n"
        # Yield f"data: [DONE]\n\n"
```


***

### `backend/services/process_map_service.py`

Two-step Mermaid diagram generation.

```python
class ProcessMapService:
    def __init__(self, delta_service: DeltaService,
                 knowledge_service: KnowledgeService)

    async def generate_mermaid(self, process_name: str) -> ProcessMapResponse
```

**Step 1**: Query `delta_service.get_steps_for_process_map(process_name)`. Also call `knowledge_service.retrieve_context_for_process(process_name, query="process flow steps sequence")` — this queries the Agent Bricks KA to enrich the input with any SOP context not yet extracted into structured steps. Merge both sources. Raise `HTTPException(404)` if no data at all.

**Step 2 — LLM call** (`temperature=0.1`, `max_tokens=2048`):
Send merged steps + SOP context as JSON to Claude:

```
Convert these process steps into a graph structure. Return ONLY valid JSON,
no markdown fences, no explanation:
{
  "nodes": [{"id": "N1", "label": str, "owner": str|null, "system": str|null,
             "type": "start|end|step|decision|exception", "regulatory": bool}],
  "edges": [{"from": "N1", "to": "N2", "label": str|null}]
}
Rules:
- First node type = "start", last = "end"
- is_decision_point=true → type "decision"
- Non-null exception_path → type "exception" node
- handoff_to → edge to terminal "end" node labelled with handoff target
- Number nodes N1, N2, N3...
```

**Step 3 — Deterministic Python conversion** (pure Python — NO LLM call):

Node type → Mermaid shape:

- `start` / `end` → `((label))` oval
- `step` → `[label\nOwner: x\nSystem: y]` rectangle
- `decision` → `{label}` diamond
- `exception` → `[/label/]` parallelogram

Regulatory nodes: append `:::regulatory`.

classDef declarations at top of every diagram:

```
classDef regulatory fill:#f97316,color:#fff,stroke:#ea580c
classDef decision fill:#003057,color:#fff
classDef exception fill:#ef4444,color:#fff
```

Edge format: `N1 -->|label| N2` if label, `N1 --> N2` if null.

**Cache**: Module-level dict `{process_name: (ProcessMapResponse, graph_json, generated_at)}`. Return cached if within 5 minutes. Invalidate when new steps written.

***

### `backend/services/supervisor_service.py`

Thin wrapper calling the Agent Bricks MAS endpoint and writing results to Delta.

```python
class SupervisorService:
    def __init__(self, delta_service: DeltaService,
                 supervisor_agent: SupervisorAgent)

    async def run_gap_analysis(self, process_name: str) -> dict:
        # Calls supervisor_agent.run_gap_analysis(process_name)
        # Parses the MAS response for structured gap data
        # Writes any new follow-ups to structured.followups via delta_service
        # Returns {"analysis": str, "gaps_found": int, "auto_resolved": int}

    async def run_conflict_detection(self) -> dict:
        # Calls supervisor_agent.run_conflict_detection()
        # Returns {"analysis": str, "conflicts_found": int, "resolved": int}

    async def run_full_supervisor(self, app_base_url: str) -> dict:
        # Calls supervisor_agent.run_full_analysis(app_base_url)
        # Parses response, writes follow-ups to Delta, returns summary
        # Returns {"analysis": str, "gaps_found": int, "conflicts_found": int,
        #          "auto_resolved": int, "followups_generated": int}
```


***

### `backend/routers/interview.py`

```
POST /api/interview/start
  Body: StartInterviewRequest
  Response: {"session_id": str, "opening_message": str, "retrieved_sources": list[str]}

POST /api/interview/message
  Body: SendMessageRequest
  Response: StreamingResponse, media_type="text/event-stream"
  Headers: Cache-Control: no-cache, X-Accel-Buffering: no
  SSE events:
    data: <text chunk>
    data: [INTERVIEW_COMPLETE]
    data: [DONE]

GET /api/interview/sessions
  Response: list[InterviewSession]

GET /api/interview/session/{session_id}
  Response: list[dict]
```


***

### `backend/routers/dashboard.py`

```
GET /api/dashboard/steps
  Query: process_name?, confidence?, needs_followup?
  Response: list[ProcessStep]

GET /api/dashboard/gaps
  Response: list[GapRecord]

GET /api/dashboard/coverage
  Response: list[CoverageData]

GET /api/dashboard/processes
  Response: list[str]

POST /api/dashboard/generate-followups
  Response: list[FollowUpRecord]

POST /api/dashboard/run-supervisor
  Body: {"process_name": str (optional — if omitted, runs across all processes)}
  Response: {"analysis": str, "gaps_found": int, "conflicts_found": int,
             "auto_resolved": int, "followups_generated": int}
  Description: Queries the Agent Bricks Supervisor Agent (MAS) to run gap analysis
               and conflict detection. The MAS orchestrates the KA (SOP lookups),
               Genie Space (structured data queries), and Interview Agent (follow-up
               generation). Can be triggered on-demand or runs automatically after
               extraction in the 30-min cron.

GET /api/dashboard/followups
  Response: list[FollowUpRecord]

GET /api/dashboard/agent-bricks-status
  Response: {"ka": ..., "ie": {"endpoint_name": str, "status": str},
             "genie": {"space_id": str, "status": str},
             "mas": {"tile_id": str, "status": str, "agents_count": int}}
  Description: Returns health status for all four Agent Bricks (KA, IE, Genie Space, MAS)

POST /api/dashboard/ingest-document
  Body: IngestDocumentRequest
  Response: {"file_written": str, "message": str}
  Description: Uploads a document to the raw.documents UC Volume. The KA will
               automatically index it on next sync — no manual chunking needed.
```


***

### `backend/routers/process_map.py`

```
GET /api/process-map/{process_name}
  Response: ProcessMapResponse
  Uses 5-minute cache

GET /api/process-map/{process_name}/export
  Query: format ("mermaid" | "json")
  format=mermaid → file download: {process_name}_process_map.mmd
  format=json    → file download: {process_name}_process_map.json
```


***

### `backend/main.py`

```python
app = FastAPI(title="AusNet Process Intelligence API", version="3.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(interview_router, prefix="/api/interview")
app.include_router(dashboard_router, prefix="/api/dashboard")
app.include_router(process_map_router, prefix="/api/process-map")

app.mount("/assets", StaticFiles(directory="frontend/dist/assets"), name="assets")

@app.get("/{full_path:path}")
async def serve_react(full_path: str):
    return FileResponse("frontend/dist/index.html")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
```


***

### `backend/app.yaml`

```yaml
command: ["sh", "-c", "cd frontend && npm run build && cd .. && python backend/main.py"]
env:
  - name: DATABRICKS_HOST
    valueFrom: "field:workspace_url"
  - name: DATABRICKS_TOKEN
    valueFrom: "field:api_token"
  - name: SERVING_ENDPOINT_NAME
    value: "claude-sonnet-4-5"
  - name: KA_ENDPOINT_NAME
    value: ""                        # Set after running init_agent_bricks.py
  - name: KA_TILE_ID
    value: ""                        # Set after running init_agent_bricks.py
  - name: IE_ENDPOINT_NAME
    value: ""                        # Set after creating IE agent in Agent Bricks UI
  - name: MAS_ENDPOINT_NAME
    value: ""                        # Set after running init_agent_bricks.py
  - name: MAS_TILE_ID
    value: ""                        # Set after running init_agent_bricks.py
  - name: GENIE_SPACE_ID
    value: ""                        # Set after running init_agent_bricks.py
  - name: CATALOG
    value: "process_intelligence"
  - name: SQL_WAREHOUSE_ID
    value: ""
  - name: APP_BASE_URL
    value: ""
permissions:
  - level: CAN_USE
    group_name: "ausnet-smes"
  - level: CAN_MANAGE
    group_name: "ausnet-analysts"
```

> **IMPORTANT**: `DATABRICKS_TOKEN` uses `field:api_token` which provides the Databricks App's managed service principal token. This is used for all Databricks API calls (Model Serving, SQL Statement Execution, Agent Bricks endpoints). The Anthropic API key is configured **only** on the External Model endpoint itself in the Serving UI — it is never injected into the app. The `KA_ENDPOINT_NAME`, `KA_TILE_ID`, `MAS_ENDPOINT_NAME`, `MAS_TILE_ID`, and `GENIE_SPACE_ID` values are output by `init_agent_bricks.py` during setup. The `IE_ENDPOINT_NAME` comes from the Agent Bricks IE page (See Agent status).


***

### `frontend/package.json`

```json
{
  "dependencies": {
    "react": "^18.3",
    "react-dom": "^18.3",
    "react-router-dom": "^6.0",
    "typescript": "^5.0",
    "tailwindcss": "^3.4",
    "@headlessui/react": "^2.0",
    "@heroicons/react": "^2.0",
    "plotly.js": "^2.30",
    "react-plotly.js": "^2.6",
    "mermaid": "^11.0",
    "axios": "^1.6",
    "date-fns": "^3.0"
  },
  "devDependencies": {
    "vite": "^5.0",
    "@vitejs/plugin-react": "^4.0",
    "autoprefixer": "^10.0",
    "postcss": "^8.0"
  },
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  }
}
```


***

### `frontend/src/types/index.ts`

```typescript
export interface InterviewSession {
  session_id: string
  process_name: string
  sme_email: string
  status: "in_progress" | "complete"
  created_at: string
  step_count: number
}

export interface ProcessStep {
  process_name: string
  step_number: number
  step_description: string
  step_owner: string | null
  step_type: string | null
  system_used: string | null
  is_decision_point: boolean
  decision_condition: string | null
  exception_path: string | null
  handoff_to: string | null
  regulatory_checkpoint: boolean
  confidence: "high" | "medium" | "low"
  needs_followup: boolean
  source_sme_email: string
}

export interface GapRecord {
  process_name: string
  step_number: number
  step_description: string
  source_sme_email: string
  session_id: string
  gap_reason: string
}

export interface CoverageData {
  process_name: string
  dimension: string
  coverage: number
}

export interface FollowUpRecord {
  followup_id: string
  process_name: string
  sme_email: string
  gap_reason: string
  followup_url: string
  status: string
}

export interface KnowledgeAnswer {
  answer: string
  sources: string[]
  process_name: string | null
}

export interface AgentBricksStatus {
  ka_endpoint_name: string
  ka_status: "ONLINE" | "PROVISIONING" | "OFFLINE"
  ka_document_count: number
  ie_endpoint_name: string
  ie_status: "ONLINE" | "PROVISIONING" | "OFFLINE"
  genie_space_id: string
  genie_status: string
  mas_endpoint_name: string
  mas_status: string
  mas_agents_count: number
}

export interface ProcessMapResponse {
  process_name: string
  mermaid: string
  node_count: number
  edge_count: number
  has_regulatory_steps: boolean
  generated_at: string
}

export interface Message {
  role: "user" | "assistant"
  content: string
  timestamp: string
}

export interface InterviewParams {
  process: string
  role: string
  followup: boolean
  context: string
  prior_session: string
}
```


***

### `frontend/src/hooks/useInterview.ts`

- **State**: `messages`, `sessionId`, `status`, `isStreaming`, `smeName`, `smeEmail`, `retrievedSources`
- **`startInterview()`**: calls `POST /api/interview/start`, sets `sessionId`, stores `retrieved_sources`, adds opening message
- **`sendMessage(text)`**: optimistic user message update → `fetch()` ReadableStream → stream chunks → `TextDecoder` strip `"data: "` → update assistant message incrementally → handle `[INTERVIEW_COMPLETE]` and `[DONE]`

***

### `frontend/src/App.tsx`

Routes:

- `/` → redirect to `/dashboard`
- `/interview` → `<InterviewPage />`
- `/dashboard` → `<DashboardPage />`
- `/process-map/:process_name` → `<ProcessMapPage />`

***

### `frontend/src/pages/InterviewPage.tsx`

1. Parse URL params: `process`, `role`, `followup`, `context`, `prior_session`
2. Before interview: SME name + email form + "Start Interview" button
```
3. After start: `<ChatWindow>`, `<TypingIndicator>` when streaming, text area + Send button
```

4. If `retrievedSources` has items: show collapsed "📚 Context loaded from X documents" banner above chat showing which SOPs were used to pre-load the agent
5. Disable Send when `isStreaming = true`
6. Auto-scroll on new messages
7. On complete: green banner "✓ Interview complete. Thank you for your time, {sme_name}."

Colour palette: navy `#003057` headers, white background, light grey agent bubbles, navy user bubbles.

***

### `frontend/src/components/ChatWindow.tsx`

Props: `messages: Message[]`, `isStreaming: boolean`

```
Renders `<MessageBubble>` per message, `<TypingIndicator>` at bottom when streaming.
```


***

### `frontend/src/components/MessageBubble.tsx`

- Agent: left-aligned, grey background, robot icon
- User: right-aligned, `#003057` background, white text
- Timestamp below bubble in small grey text
- Bold and newlines via simple regex (no markdown library)

***

### `frontend/src/components/TypingIndicator.tsx`

Three dots, Tailwind `animate-bounce`, staggered delays: `0ms`, `150ms`, `300ms`.

***

### `frontend/src/components/StepsTable.tsx`

Reusable table. Props: `data: any[]`, `columns: {key: string, label: string, render?: (val) => ReactNode}[]`
Confidence pills: high=green, medium=amber, low=red.
Status badges: complete=green pill, in_progress=amber pill.

***

### `frontend/src/components/GapReport.tsx`

Gap records table. "Generate Follow-up Links" button → `POST /api/dashboard/generate-followups` → second table with copy-to-clipboard per row.

***

### `frontend/src/components/CoverageHeatmap.tsx`

Plotly heatmap via `react-plotly.js`:

- 2D z-matrix: processes × 7 dimensions
- Colour scale: `[[0, '#ef4444'], [0.5, '#f97316'], [1, '#22c55e']]`
- `zmin=0`, `zmax=1`, `responsive: true`

**Coverage Heatmap Data Source** — `get_coverage_data()` in `DeltaService` computes dimension coverage **heuristically** from the `structured.steps` table, since the extraction schema produces step-level data, not dimension-level scores. The logic per process:

| Dimension | Coverage Rule |
| :-- | :-- |
| TRIGGER | `1.0` if any step has `step_number=1` with a non-null `step_description`; `0.0` otherwise |
| STEPS | `1.0` if `COUNT(steps) >= 3`; `0.5` if 1-2 steps; `0.0` if none |
| OWNERS | Fraction of steps where `step_owner IS NOT NULL` (e.g. 4/6 = 0.67, rounded to nearest 0.0/0.5/1.0) |
| SYSTEMS | Fraction of steps where `system_used IS NOT NULL`, same rounding |
| DECISIONS | `1.0` if any step has `is_decision_point=TRUE`; `0.5` if steps exist but none are decision points; `0.0` if no steps |
| EXCEPTIONS | Fraction of steps where `exception_path IS NOT NULL`, same rounding |
| HANDOFFS | `1.0` if any step has `handoff_to IS NOT NULL`; `0.0` otherwise |

Rounding rule: `>=0.75 → 1.0`, `>=0.25 → 0.5`, `<0.25 → 0.0`. This gives a coarse but useful signal.

The SQL query in `get_coverage_data()` computes all of this in a single `GROUP BY process_name` query, then pivots into one row per process × dimension for the heatmap.

***

### `frontend/src/components/ProcessMap.tsx`

Props: `diagramDefinition: string`, `processName: string`, `hasRegulatorySteps: boolean`

```typescript
mermaid.initialize({
  startOnLoad: false,
  theme: 'base',
  themeVariables: {
    primaryColor: '#003057',
    primaryTextColor: '#ffffff',
    primaryBorderColor: '#001f3d',
    lineColor: '#64748b',
    background: '#ffffff',
    fontSize: '14px'
  },
  flowchart: { curve: 'basis', padding: 20 }
})
```

- `useEffect` + `useRef` → `mermaid.render()` → inject SVG
- Container: `overflow: auto`, `min-height: 400px`
- Loading spinner while rendering
- On error: red banner + raw `<pre>` block
- If `hasRegulatorySteps`: amber banner above diagram

***

### `frontend/src/components/ProcessMapExportButton.tsx`

`@headlessui/react Menu` with:

- "Download as .mmd" → file download
- "Download as JSON" → file download
- "Copy Mermaid to Clipboard" → clipboard + 2s "Copied!" toast

***

### `frontend/src/pages/ProcessMapPage.tsx`

1. `useParams` for `process_name`
2. Fetch `GET /api/process-map/{process_name}`
3. Loading: grey skeleton
```
4. Success: navy h1, metadata row, `<ProcessMapExportButton>` right, `<ProcessMap>` full height
```

5. 404: friendly message with link to start an interview

***

### `frontend/src/pages/DashboardPage.tsx`

6 tabs using `@headlessui/react Tab`:

**Tab 1 — Interview Status**: Sessions table with status badges + Refresh button.

**Tab 2 — Process Steps**: Process/confidence/followup filters. `<StepsTable>` with colour coding.

**Tab 3 — Gap Report**: `<GapReport>` with follow-up generation.

**Tab 4 — Coverage Heatmap**: `<CoverageHeatmap>`.

**Tab 5 — Process Maps**:

- 3-column card grid (1 on mobile)
- Each card: process name, "View Map" button, "Generate" button (inline preview), orange "⚠ Regulatory" badge if applicable

**Tab 6 — Agent Bricks**:

- Fetch `GET /api/dashboard/agent-bricks-status` on tab activate
- **Four status cards** in a 2×2 grid (or row on wide screens):
  - **KA card**: "AusNet Process Knowledge Base" — status badge (green ONLINE / amber PROVISIONING / red OFFLINE), document count, endpoint name
  - **IE card**: "AusNet Process Step Extractor" — status badge, endpoint name, link to IE quality dashboard in Agent Bricks UI
  - **Genie card**: "Process Intelligence Explorer" — status badge, space ID, link to open in Databricks UI
  - **MAS card**: "AusNet Process Gap Analyzer" — status badge, sub-agent count (3), endpoint name
- **Document Upload** section: file path input (e.g. `/Volumes/process_intelligence/raw/documents/asset_inspection_sop.pdf`), process name dropdown, doc type dropdown. On submit: calls `POST /api/dashboard/ingest-document` → uploads to Volume → shows success toast "Document uploaded. KA will index on next sync."
- **Run Gap Analysis** section: process name dropdown (or "All Processes"), "Analyze" button → calls `POST /api/dashboard/run-supervisor` → shows MAS response in a formatted panel with gaps found, auto-resolved, and follow-ups generated

***

### `jobs/extraction_job.py`

See Section 7 — queries the **Agent Bricks Information Extraction** endpoint to extract structured process steps from interview transcripts, followed by Agent Bricks MAS gap analysis. Runs as a 30-minute scheduled Databricks Workflow or a Lakeflow pipeline.

After each successful extraction, writes the interview summary to the UC Volume so the Agent Bricks KA automatically indexes it for future interviews.

***

### `tests/test_interview_agent.py`

Mock all LLM (OpenAI SDK), SQL Statement Execution, and KA endpoint calls:

1. System prompt loads and template variables inject correctly including `partial_context`
2. `load_context` node correctly merges KA endpoint response with structured steps fallback
3. `detect_vagueness` returns `is_vague=True` for vague inputs, `False` for specific inputs
4. `check_dimensions` returns correct covered/uncovered lists
5. `end_interview` sets `interview_complete=True` and calls `ingest_completed_interview`
6. Agent transitions: `generate_question` → `detect_vagueness` → `probe` when vague

***

### `tests/test_knowledge_service.py`

Mock the KA endpoint (OpenAI SDK calls):

1. `retrieve_context_for_process()` returns formatted context string when KA has knowledge
2. `retrieve_context_for_process()` returns "No prior documentation found" when KA has no data
3. `answer_process_question()` returns `{"answer": str, "sources": list}`
4. `ingest_completed_interview()` writes summary file to UC Volume
5. `get_ka_status()` returns correct status dict structure

***

### `tests/test_extraction_job.py`

Mock all SQL Statement Execution and IE endpoint calls:

1. `reconstruct_transcript()` correctly interleaves and orders messages
2. IE endpoint is called with the transcript (no system prompt or JSON schema — IE agent handles this)
3. Malformed/missing IE response is caught and logged without crashing
4. Anti-join logic correctly identifies unprocessed sessions
5. `extracted_at` is always populated
6. `ingest_completed_interview` is called after successful extraction
7. IE endpoint name is read from `IE_ENDPOINT_NAME` env var

***

### `tests/test_api.py`

Mock all SQL Statement Execution, LLM (OpenAI SDK), and Agent Bricks endpoint calls:

1. `POST /api/interview/start` returns 200 with `session_id`, `opening_message`, `retrieved_sources`
2. `POST /api/interview/message` returns `text/event-stream`
3. `GET /api/dashboard/steps` returns 200
4. `GET /api/dashboard/gaps` returns 200
5. `POST /api/dashboard/generate-followups` returns 200
6. `[INTERVIEW_COMPLETE]` SSE event emitted correctly
7. `GET /api/dashboard/agent-bricks-status` returns 200 with KA, IE, Genie, MAS status
8. `POST /api/dashboard/ingest-document` returns 200 with file path
9. `POST /api/dashboard/run-supervisor` returns 200 with analysis summary
9. `GET /api/process-map/{process_name}` returns 200 with mermaid string
10. `GET /api/process-map/{process_name}` returns 404 when no data
11. Export endpoints return correct `Content-Disposition` headers
12. Mermaid string starts with `"flowchart TD"`
13. Regulatory nodes contain `":::regulatory"`
14. Deterministic graph-to-Mermaid function tested with known input/output (pure function, no mocking)

***

### `requirements.txt`

```
langgraph>=0.2
mlflow>=2.15
openai>=1.30
fastapi>=0.111
uvicorn[standard]>=0.30
python-multipart>=0.0.9
sse-starlette>=2.0
databricks-sdk>=0.28
pydantic>=2.7
pandas>=2.0
pytest>=8.0
httpx>=0.27
python-dotenv>=1.0
```

> **Changes from v3.0**:
> - Replaced `anthropic` with `openai` (External Model endpoints expose OpenAI-compatible API)
> - Removed `databricks-connect` (replaced by SQL Statement Execution API via `databricks-sdk`)
> - Removed `databricks-vectorsearch` (Vector Search is now managed by Agent Bricks KA — no direct SDK calls needed)
> - Removed `pypdf` (document chunking is handled by Agent Bricks KA automatically)
> - Removed `langchain` (no longer needed — LangGraph is used directly for the interview agent, Agent Bricks MAS handles orchestration)
> - Removed `databricks-agents` (the `InformationExtractor` class does not exist; extraction uses `openai` SDK)


***

## 8. Global Coding Standards

### Conversation Length Strategy

A thorough SME interview covering all 7 dimensions may reach 30-50 turns. To prevent token limit issues when replaying conversation history (stateless pattern), `agent_service.py` must implement a **sliding window with summarisation**:

1. If total conversation is **≤20 turns**: replay full history verbatim (no truncation)
2. If total conversation is **>20 turns**: summarise turns 1 through N-10 into a condensed context block (using a single LLM call with `max_tokens=512`, `temperature=0`), then include only the last 10 turns verbatim. The summary is prepended as a system message: *"Summary of the interview so far: {summary}"*
3. The system prompt + partial_context + summary + last 10 turns must fit within **~150K tokens** (leaving headroom for the response). If the partial_context from Vector Search is very large, truncate it to the top-3 chunks instead of top-5.

This ensures long interviews never hit token limits while preserving recent conversational context for natural flow.

### General Standards

- All Python: syntactically correct, runnable given correct env vars, type hints, docstrings on all functions
- All TypeScript/React: fully type-safe, no `any` except unavoidable, prop interfaces on all components
- `async/await` throughout FastAPI — no blocking calls in route handlers
- Delta writes must never block SSE stream — use `asyncio.create_task()` or `BackgroundTasks`
- LLM settings: `max_tokens=2048` for extraction/map generation, `max_tokens=512` for single-turn; `temperature=0.2` globally, `temperature=0.1` for process map graph structure call
- The deterministic graph-to-Mermaid function in `process_map_service.py` must be a **pure Python function** — no LLM, no side effects, fully unit testable
- React: every data fetch must handle loading, error, and empty states
- Never hardcode workspace URLs, tokens, catalog names, or endpoint names
- Add `# TODO: replace with production values` where demo shortcuts are taken
- Where a Databricks-specific API is used, add a comment with the docs URL

***

## 9. Deployment Checklist

In order — every step required before the app will run:

1. Enable Unity Catalog in the Azure Databricks workspace
2. Enable Vector Search in the workspace (required by Agent Bricks KA)
3. Create a SQL Warehouse and note the warehouse ID
4. Create the External Model endpoint named `claude-sonnet-4-5` in the Databricks Serving UI, pointing to Anthropic Claude Sonnet 4.5 (enter the Anthropic API key **on the endpoint configuration page** — it is NOT stored as a workspace secret or injected into the app)
5. Verify the Foundation Model endpoint `databricks-gte-large-en` is available (used by Agent Bricks KA for embeddings)
6. Create workspace groups: `ausnet-smes`, `ausnet-analysts`
7. Run `setup/init_catalog.py` — creates all Unity Catalog objects, tables, and volumes
8. Upload any existing AusNet SOPs or process documents to the `process_intelligence.raw.documents` Volume
9. Deploy `agents/interview_agent.py` — run deployment block to register and serve at endpoint `process-interview-agent`
10. Run `setup/init_agent_bricks.py` — creates the four Agent Bricks:
    - **KA**: "AusNet Process Knowledge Base" (auto-indexes documents in the Volume)
    - **IE**: "AusNet Process Step Extractor" (created via Agent Bricks UI → Information Extraction → Build; configure with `raw.interviews` table, transcript column, and the sample JSON schema from init_agent_bricks.py Step 2; tune quality in the Build tab)
    - **Genie Space**: "Process Intelligence Explorer" (over structured.steps + followups)
    - **MAS**: "AusNet Process Gap Analyzer" (orchestrates KA + Genie + Interview Agent)
    - Wait for all endpoints to reach `ONLINE` status (2-5 minutes)
    - Note the output env vars: `KA_ENDPOINT_NAME`, `KA_TILE_ID`, `IE_ENDPOINT_NAME`, `MAS_ENDPOINT_NAME`, `MAS_TILE_ID`, `GENIE_SPACE_ID`
11. Set env vars in `backend/app.yaml`: `SQL_WAREHOUSE_ID`, `APP_BASE_URL`, `KA_ENDPOINT_NAME`, `KA_TILE_ID`, `IE_ENDPOINT_NAME`, `MAS_ENDPOINT_NAME`, `MAS_TILE_ID`, `GENIE_SPACE_ID`
12. Deploy the Databricks App: `databricks apps deploy process-intelligence --source-code-path /path/to/process-intelligence`
13. Create a Databricks Workflow running `jobs/extraction_job.py` on cron `0/30 * * * *` (runs IE extraction + MAS gap analysis) — or use the Lakeflow pipeline generated by the IE agent's **Use → Create ETL pipeline** option
14. Verify: open app URL → complete test interview → trigger extraction job manually → check `structured.steps` populated → check KA has indexed the interview summary → run gap analysis from dashboard → view coverage heatmap → open process map tab → query Genie Space with natural language
15. (Optional) Run IE evaluation: go to the IE agent's Quality tab → Run evaluation with labeled data to verify extraction quality and cost-quality tradeoffs

***

## 10. Out of Scope (v1)

- Microsoft Teams bot integration (v2)
- Direct Visio/Signavio process map export (v2)
- Real-time Celonis Delta Sharing connection (documented in README as next step)
- Multi-language support
- Fine-tuning on AusNet-specific process data
- Email sending for follow-up notifications (URLs generated, sending deferred to v2)

