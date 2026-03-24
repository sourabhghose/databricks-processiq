# AusNet Process Intelligence Platform — Build Context

> **Last updated**: 2026-03-23 (session 3)
> **PRD version**: 3.2 (Agent Bricks IE Integration)
> **PRD location**: `/Users/sourabh.ghose/Downloads/AusNet Process Intelligence Platform — Product Req.md`
> **Prior chat**: [AusNet Process Intel Build](816657df-1185-40ad-b863-03f929e40321)

---

## 1. Project Overview

An AI-powered process knowledge management platform for AusNet, built on Databricks. It replaces slow, manual process workshops with asynchronous AI-driven interviews that capture tribal knowledge, extract structured process steps, detect gaps, and generate visual process maps.

### Key capabilities

| Capability | Implementation |
|---|---|
| AI Interview Agent | LLM-driven multi-turn conversations with SMEs, streaming responses |
| Structured Extraction | Agent Bricks Information Extraction (Beta) to auto-populate Delta tables |
| Knowledge Retrieval | Agent Bricks Knowledge Assistant (managed RAG over UC Volumes) |
| SQL Exploration | Agent Bricks Genie Space over structured UC tables |
| Gap Analysis & Orchestration | Agent Bricks Supervisor Agent (MAS) |
| Process Map Visualization | LLM-generated Mermaid.js diagrams from structured steps |
| Dashboard | Coverage heatmaps, gap reports, steps tables, Agent Bricks status |

---

## 2. Databricks Workspace

### Active Deployment: e2-demo-field-eng

| Property | Value |
|---|---|
| Workspace URL | `https://e2-demo-field-eng.cloud.databricks.com` |
| CLI profile | `e2-demo-field-eng` |
| Auth type | `databricks-cli` |
| Cloud | AWS |

### FEVM Workspace (archived — 502 proxy issue)

| Property | Value |
|---|---|
| Workspace name | `ausnet-process-intel` |
| Workspace URL | `https://fevm-ausnet-process-intel.cloud.databricks.com` |
| Org ID | `7474646159107961` |
| CLI profile | `fe-vm-ausnet-process-intel` |
| Status | BLOCKED — Apps proxy routing broken in all FEVM workspaces |

### Unity Catalog

| Object | Full Name |
|---|---|
| Catalog | `ausnet_process_intel_catalog` |
| Schema (raw) | `ausnet_process_intel_catalog.raw` |
| Schema (structured) | `ausnet_process_intel_catalog.structured` |
| Schema (models) | `ausnet_process_intel_catalog.models` |
| Table | `ausnet_process_intel_catalog.raw.interviews` |
| Table | `ausnet_process_intel_catalog.structured.steps` |
| Table | `ausnet_process_intel_catalog.structured.followups` |
| Volume | `ausnet_process_intel_catalog.raw.documents` |

### SQL Warehouse

| Property | Value |
|---|---|
| ID | `6a5047272445b0c3` |
| Name | Serverless Starter Warehouse |
| Size | Small |
| State | STOPPED (auto-starts on query) |

---

## 3. Databricks App (e2-demo-field-eng)

| Property | Value |
|---|---|
| App name | `ausnet-process-intel` |
| App URL | `https://ausnet-process-intel-1444828305810485.aws.databricksapps.com` |
| Source code path (workspace) | `/Workspace/Users/sourabh.ghose@databricks.com/process-intelligence` |
| Deployment state | SUCCEEDED |

### Known issue — 502 Bad Gateway on user traffic

The app process starts correctly (`compute_status: ACTIVE`, `app_status: RUNNING`) and the deployment always returns `SUCCEEDED`. However, **all authenticated user requests through the `*.aws.databricksapps.com` proxy return 502 "App Not Available"**.

Root cause confirmed: This is an **FEVM workspace infrastructure issue** — the Apps proxy network routing is broken for this workspace. It is NOT an app code, config, or permission issue:
- Verified with a bare-minimum "Hello World" FastAPI app (same 502)
- App works perfectly locally (`/health` → `{"status":"ok"}`, `/metrics` → `ok`)
- `enableIpAccessLists: true` — added `0.0.0.0/0` ALLOW list to rule out IP filtering → 502 persists
- All env vars correct in `app.yaml` (SERVING_ENDPOINT_NAME, SQL_WAREHOUSE_ID, CATALOG, etc.)
- SP has `workspace-access`, `databricks-sql-access`, catalog grants, and CAN_USE on SQL warehouse
- `SERVING_ENDPOINT_NAME` updated to `databricks-claude-sonnet-4-5` (Databricks-managed endpoint, no key needed)

**Resolution options**:
1. Deploy to a non-FEVM workspace where Apps is fully supported (recommended)
2. Enable Databricks Apps proxy via account-level admin console for this FEVM workspace
3. Run locally: `uvicorn backend.main:app --host 0.0.0.0 --port 8080`

### Agent Bricks API availability

The correct API paths (from `databricks_tools_core` internal SDK):
- KA create: `POST /api/2.0/knowledge-assistants` → **404 on all accessible workspaces**
- MAS create: `POST /api/2.0/multi-agent-supervisors` → **404 on all accessible workspaces**
- Genie create: `POST /api/2.0/data-rooms/` → **works ✅** (used, see app.yaml)
- Tile listing: `GET /api/2.0/tiles` → **works ✅**

The old `init_agent_bricks.py` paths (`/api/2.0/preview/agent-bricks/*`) return 404 everywhere.

**Current status**: Genie space created (ID: `01f1268064901f5b851e43eeef9e900e`). KA and MAS use `databricks-claude-sonnet-4-5` as fallback (functional but without document retrieval).

**To create real KA/MAS tiles**: Use Databricks Agents UI (Mosaic AI → Agent Bricks → Create tile) in the e2-demo-field-eng workspace. Then update `KA_ENDPOINT_NAME`, `KA_TILE_ID`, `MAS_ENDPOINT_NAME`, `MAS_TILE_ID` in both `app.yaml` files and redeploy.

---

## 4. Project Structure

```
process-intelligence/                  ← /Users/sourabh.ghose/process-intelligence
├── app.py                             # Minimal test app (temporary, for 502 debugging)
├── app.yaml                           # Currently: minimal test config (needs restore)
├── requirements.txt                   # Python dependencies
├── backend/
│   ├── __init__.py
│   ├── main.py                        # FastAPI entry point — serves API + React SPA
│   ├── app.yaml                       # Full app.yaml with all env vars (RESTORE THIS)
│   ├── models/
│   │   └── schemas.py                 # Pydantic models for all API request/response types
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── dashboard.py               # GET /api/dashboard/* — stats, steps, gaps, heatmap, agent-bricks-status
│   │   ├── interview.py               # POST /api/interview/start, /send — streaming interview agent
│   │   └── process_map.py             # GET /api/process-map/{name} — Mermaid generation
│   └── services/
│       ├── __init__.py                # get_openai_client() — uses Config() auto-injected SP creds
│       ├── agent_service.py           # Interview agent: start_interview(), stream_response()
│       ├── delta_service.py           # Delta Lake CRUD via Statement Execution API
│       ├── knowledge_service.py       # Agent Bricks KA wrapper: retrieve_context, answer, ingest
│       ├── process_map_service.py     # LLM → graph JSON → Mermaid conversion
│       └── supervisor_service.py      # Agent Bricks MAS wrapper: gap analysis, conflict detection
├── prompts/
│   └── interview_system_prompt.txt    # System prompt template for the interview agent
├── setup/
│   └── init_catalog.py                # Creates UC catalog, schemas, tables, volumes (run once)
└── frontend/
    ├── package.json                   # React + Vite + Tailwind + Mermaid + Plotly
    ├── tsconfig.json
    ├── vite.config.ts
    ├── tailwind.config.js
    ├── postcss.config.js
    ├── index.html
    ├── dist/                          # Pre-built production assets (deployed to workspace)
    │   ├── index.html
    │   └── assets/                    # JS/CSS chunks
    ├── node_modules/                  # NOT deployed to workspace
    └── src/
        ├── main.tsx                   # React entry point
        ├── index.css                  # Tailwind imports
        ├── App.tsx                    # Router: /, /interview, /dashboard, /process-map
        ├── types/index.ts             # TypeScript interfaces matching backend schemas
        ├── hooks/
        │   ├── useInterview.ts        # SSE streaming hook for interview chat
        │   └── useDashboard.ts        # Dashboard data fetching hooks
        ├── pages/
        │   ├── InterviewPage.tsx      # Full interview UI with chat + steps table
        │   ├── DashboardPage.tsx      # 6-tab dashboard: Overview, Steps, Gaps, Heatmap, Map, Agent Bricks
        │   └── ProcessMapPage.tsx     # Interactive Mermaid process flow diagram
        └── components/
            ├── ChatWindow.tsx         # Scrollable chat container
            ├── MessageBubble.tsx      # User/agent message styling
            ├── TypingIndicator.tsx    # Animated typing dots
            ├── StepsTable.tsx         # Sortable/filterable process steps table
            ├── GapReport.tsx          # Gap analysis display with severity badges
            ├── CoverageHeatmap.tsx    # Plotly heatmap of process coverage
            ├── ProcessMap.tsx         # Mermaid.js diagram renderer
            ├── ProcessMapExportButton.tsx  # SVG/PNG export
            ├── ProcessHeader.tsx      # Page header with process selector
            └── StatusBar.tsx          # Connection status indicator
```

---

## 5. Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, TypeScript, Tailwind CSS |
| Charting | Plotly.js (heatmaps), Mermaid.js (process maps) |
| Backend | FastAPI, uvicorn |
| LLM | Databricks External Models (Claude Sonnet 4.5) via OpenAI SDK |
| Data | Delta Lake (via Statement Execution API / `databricks-sdk`) |
| RAG | Agent Bricks Knowledge Assistant (UC Volumes) |
| Extraction | Agent Bricks Information Extraction (Beta) |
| SQL exploration | Agent Bricks Genie Space |
| Orchestration | Agent Bricks Supervisor Agent (MAS) |
| Auth | Databricks App service principal (auto-injected `DATABRICKS_CLIENT_ID/SECRET`) |
| Observability | MLflow Tracing |

---

## 6. Configuration

### `backend/app.yaml` (authoritative — to be restored to root `app.yaml` once 502 is resolved)

```yaml
command: ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8080"]
env:
  - name: SERVING_ENDPOINT_NAME
    value: "claude-sonnet-4-5"
  - name: KA_ENDPOINT_NAME
    value: ""                          # Populate after Agent Bricks KA creation
  - name: KA_TILE_ID
    value: ""
  - name: IE_ENDPOINT_NAME
    value: ""                          # Populate after Agent Bricks IE creation
  - name: MAS_ENDPOINT_NAME
    value: ""                          # Populate after Agent Bricks MAS creation
  - name: MAS_TILE_ID
    value: ""
  - name: GENIE_SPACE_ID
    value: ""                          # Populate after Genie Space creation
  - name: CATALOG
    value: "ausnet_process_intel_catalog"
  - name: SQL_WAREHOUSE_ID
    value: "6a5047272445b0c3"
  - name: APP_BASE_URL
    value: "https://ausnet-process-intel-7474646159107961.aws.databricksapps.com"
```

### Authentication pattern

Services no longer use `DATABRICKS_HOST` / `DATABRICKS_TOKEN` env vars. Instead, all OpenAI clients are built via `backend/services/__init__.py:get_openai_client()`, which uses `databricks.sdk.core.Config()` to auto-detect the service principal credentials injected by Databricks Apps (`DATABRICKS_CLIENT_ID` / `DATABRICKS_CLIENT_SECRET`).

`DeltaService` uses `WorkspaceClient()` (same auto-detection) for the Statement Execution API.

---

## 7. Completed Work

| # | Task | Status |
|---|------|--------|
| 1 | PRD written and reviewed (v3.2 with Agent Bricks IE) | DONE |
| 2 | FEVM workspace provisioned (`ausnet-process-intel`) | DONE |
| 3 | CLI authenticated (`fe-vm-ausnet-process-intel` profile) | DONE |
| 4 | Unity Catalog created (catalog, 3 schemas, 3 tables, 1 volume) | DONE |
| 5 | FastAPI backend built (5 services, 3 routers, schemas) | DONE |
| 6 | React frontend built (3 pages, 10 components, hooks, types) | DONE |
| 7 | Frontend compiled (`npm run build` → `frontend/dist/`) | DONE |
| 8 | `requirements.txt` created | DONE |
| 9 | Project synced to workspace (`/Workspace/Users/sourabh.ghose@databricks.com/process-intelligence`) | DONE |
| 10 | Databricks App created and deployed | DONE |
| 11 | App port fixed (8000 → 8080) | DONE |
| 12 | Auth fixed (removed broken `valueFrom: field:*`, use `Config()`) | DONE |
| 13 | `node_modules` removed from workspace (was causing deployment timeout) | DONE |
| 14 | Root `app.yaml` restored to `backend.main:app` with all env vars | DONE |
| 15 | `setup/init_agent_bricks.py` created (KA, IE, Genie, MAS via REST API) | DONE |
| 16 | `agents/interview_agent.py` created (LangGraph + MLflow pyfunc + deploy code) | DONE |
| 17 | `agents/supervisor_agent.py` created (standalone MAS wrapper for jobs) | DONE |
| 18 | `jobs/extraction_job.py` created (IE pipeline, Delta write, KA ingest, MAS) | DONE |
| 19 | Test suite created (`tests/` with 4 test files, ~60 tests) | DONE |

---

## 8. Remaining Work

| # | Task | Status | Notes |
|---|------|--------|-------|
| 1 | **Fix 502 proxy issue (FEVM)** | DONE | Switched to e2-demo-field-eng. FEVM workspace archived. |
| 2 | **Create External Model endpoint** | DONE | Using `databricks-claude-sonnet-4-5` (managed) |
| 3 | **Create Genie Space** | DONE | `01f1268064901f5b851e43eeef9e900e` — "Process Intelligence Explorer" |
| 4 | **Create KA tile** | PENDING | Create via Databricks Agents UI → Mosaic AI → Agent Bricks → Knowledge Assistant. Point at `/Volumes/ausnet_process_intel_catalog/raw/documents`. Update `KA_ENDPOINT_NAME`, `KA_TILE_ID` in app.yaml. |
| 5 | **Create IE tile** | PENDING | Create via UI → Information Extraction. Source: `ausnet_process_intel_catalog.raw.interviews`. Update `IE_ENDPOINT_NAME`. |
| 6 | **Create MAS tile** | PENDING | Create via UI → Supervisor Agent. Agents: KA + Genie + interview endpoint. Update `MAS_ENDPOINT_NAME`, `MAS_TILE_ID`. |
| 7 | **Deploy interview agent** | PENDING | `python3 agents/interview_agent.py --deploy` — registers to UC + creates Model Serving endpoint |
| 8 | **End-to-end testing** | PENDING | Full interview → extraction → dashboard flow |

---

## 9. Key Fixes Applied During Build

| Issue | Root Cause | Fix |
|---|---|---|
| SDK mismatch | PRD used `anthropic` SDK for External Models | Changed to `openai` SDK (Databricks External Models are OpenAI-compatible) |
| `app.yaml` token | `valueFrom: "field:api_token"` requires unconfigured resources | Removed; use `Config()` auto-detection of SP credentials |
| `databricks-connect` | Not suitable for serverless Apps | Replaced with `databricks-sdk` Statement Execution API |
| `wait_timeout` | 60s exceeds API max of 50s | Changed to `"50s"` in `init_catalog.py` and `delta_service.py` |
| Catalog creation | FEVM comes with pre-created catalog | Use `ausnet_process_intel_catalog` instead of `CREATE CATALOG` |
| `DEFAULT` clauses | Delta feature not enabled in workspace | Removed all `DEFAULT` from `CREATE TABLE` DDL |
| NPM registry outage | `registry.npmjs.org` 503 errors | Temporarily used `registry.npmmirror.com` mirror |
| App port | Databricks Apps expects 8080, code used 8000 | Changed to port 8080 in `main.py` and `app.yaml` |
| `app.yaml` location | Must be at source code root, was in `backend/` | Copied to project root |
| `node_modules` in workspace | Deployment timeout (too many files) | Deleted from workspace; only `dist/` is needed |
| IE brick missing | Initially said it didn't exist | User corrected; researched and integrated Agent Bricks IE (Beta) |
| 502 root cause (session 2) | Old workspace `app.yaml` had no env vars → `KeyError: SQL_WAREHOUSE_ID` on startup | Restored all env vars; confirmed via deployment test |
| `/health` and `/metrics` 502 | FastAPI `/{full_path:path}` catch-all intercepted both routes | Added explicit route handlers before the SPA catch-all |
| `claude-sonnet-4-5` empty key | Created External Model endpoint with no Anthropic key | Deleted it; use managed `databricks-claude-sonnet-4-5` endpoint instead |
| Agent Bricks in FEVM | All `/api/2.0/preview/agent-bricks/*` return 404 | FEVM workspace limitation; create via UI in standard workspace |
| 502 on e2-demo-field-eng (session 3) | App deployed but Databricks Apps use browser OAuth — Bearer token gives 302→redirect, not direct response | Expected. App works in browser. |
| KA/MAS API 404 everywhere | `/api/2.0/knowledge-assistants` and `/api/2.0/multi-agent-supervisors` return ENDPOINT_NOT_FOUND on all available workspaces | Use `databricks-claude-sonnet-4-5` as fallback; create real tiles via Agents UI |
| `POST /api/2.0/tiles` KieConfig error | `tile_type=1` is KIE (not KA). KA is `tile_type=3` but returns "Unsupported Tile type" | Correct path is `/api/2.0/knowledge-assistants` which is unavailable |
| Genie REST needs `serialized_space` | `/api/2.0/genie/spaces` POST requires serialized proto field | Use `/api/2.0/data-rooms/` instead — works without serialized_space |

---

## 10. How to Run Locally

```bash
cd /Users/sourabh.ghose/Cursor-Projects/process-intelligence

# Set env vars for local development (e2-demo-field-eng)
export DATABRICKS_CONFIG_PROFILE="e2-demo-field-eng"
export SQL_WAREHOUSE_ID="e9b34f7a2e4b0561"
export CATALOG="ausnet_process_intel_catalog"
export SERVING_ENDPOINT_NAME="databricks-claude-sonnet-4-5"
export KA_ENDPOINT_NAME="databricks-claude-sonnet-4-5"
export MAS_ENDPOINT_NAME="databricks-claude-sonnet-4-5"
export GENIE_SPACE_ID="01f1268064901f5b851e43eeef9e900e"

# Start backend (serves React frontend from frontend/dist/)
uvicorn backend.main:app --host 0.0.0.0 --port 8080 --reload

# Open http://localhost:8080
```

To rebuild the frontend:

```bash
cd frontend
npm install
npm run build
```

---

## 11. Workspace Sync Commands

```bash
PROFILE="fe-vm-ausnet-process-intel"
WS_BASE="/Workspace/Users/sourabh.ghose@databricks.com/process-intelligence"

# Upload a single file
databricks workspace import "$WS_BASE/<path>" \
  --file=/Users/sourabh.ghose/process-intelligence/<path> \
  --format=AUTO --overwrite --profile=$PROFILE

# For Python files, add --language=PYTHON
databricks workspace import "$WS_BASE/backend/main.py" \
  --file=/Users/sourabh.ghose/process-intelligence/backend/main.py \
  --format=AUTO --overwrite --language=PYTHON --profile=$PROFILE

# Deploy the app
databricks apps deploy ausnet-process-intel \
  --source-code-path=$WS_BASE --profile=$PROFILE
```

**Do NOT use `databricks sync`** — it uploads `node_modules` and causes deployment timeouts. Upload individual files or use `workspace import-dir` with a `.gitignore` that excludes `node_modules`.
