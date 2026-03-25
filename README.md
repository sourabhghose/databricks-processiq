# ProcessIQ

AI-powered process intelligence platform built on Databricks. Captures institutional knowledge from SME interviews, structures it into Delta tables, and surfaces it through interactive dashboards, natural language queries, and auto-generated SOPs.

## What it does

- **Conducts AI interviews** with subject matter experts to extract process steps, owners, systems, decisions, exceptions, and handoffs
- **Structures raw transcripts** into searchable Delta tables via an LLM extraction pipeline
- **Surfaces insights** through a React dashboard: coverage heatmaps, gap prioritisation, process maps, risk scores, SME coverage maps, and process comparisons
- **Integrates Agent Bricks**: Knowledge Assistant (RAG over interview summaries) + Genie Space (natural language → SQL)
- **Exports SOPs** as downloadable Markdown documents from any documented process

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React + TypeScript + Vite + TailwindCSS |
| Backend | FastAPI (Python 3.11+) |
| AI | Databricks Foundation Models (Claude Sonnet), LangGraph agents |
| Storage | Delta Lake on Unity Catalog |
| Analytics | Databricks SQL (Statement Execution API + Genie) |
| Platform | Databricks Apps |

---

## Deployment

### Prerequisites

- **Databricks CLI** `>= 0.240` — [install guide](https://docs.databricks.com/en/dev-tools/cli/install.html)
- **Python** `>= 3.11`
- A Databricks workspace with **Mosaic AI / Agent Bricks** enabled

---

### Step 1 — Clone and authenticate

```bash
git clone https://github.com/sourabhghose/databricks-processiq.git
cd databricks-processiq

databricks auth login --host <your-workspace-url> --profile processiq
```

---

### Step 2 — Deploy infrastructure

Creates the SQL Warehouse, Databricks App, and registers all jobs in one command:

```bash
# Dev (default — catalog: process_intelligence_dev)
databricks bundle deploy -p processiq

# Production (catalog: process_intelligence, warehouse size: Small)
databricks bundle deploy --target prod -p processiq

# Custom catalog name
databricks bundle deploy --target prod --var "catalog=acme_process_intel" -p processiq
```

---

### Step 3 — Run catalog setup

Creates all Unity Catalog objects (idempotent — safe to re-run):

```bash
databricks bundle run processiq_setup --target prod -p processiq
```

Wait for `Run succeeded`. This creates:

```
<catalog>/
  raw/
    interviews          # raw SME conversation turns (Delta)
  structured/
    steps               # extracted process steps (Delta)
    followups           # follow-up actions (Delta)
  models/               # reserved for fine-tuning artifacts
  Volumes/
    raw/documents/      # interview summaries for KA indexing
```

---

### Step 4 — Create Knowledge Assistant *(UI — one time)*

The KA tile must be created via the Databricks UI:

1. Go to **Mosaic AI → Agent Bricks → Create tile → Knowledge Assistant**
2. **Volume path**: `/Volumes/<catalog>/raw/documents`
3. **Name**: `ProcessIQ Knowledge Base`
4. Click **Create** — wait for status → **ONLINE** (2–5 min)

---

### Step 5 — Run Agent Bricks setup

Discovers the KA tile, creates the Genie Space, and wires everything into the app:

```bash
databricks bundle run processiq_agent_bricks --target prod -p processiq
```

The script prints a summary of what was found. If the KA tile wasn't found, complete Step 4 first then re-run.

If IDs aren't auto-patched, set them manually on next deploy:

```bash
databricks bundle deploy --target prod \
  --var "ka_endpoint_name=ka-<id>-endpoint" \
  --var "ka_tile_id=<tile-uuid>" \
  --var "genie_space_id=<space-id>" \
  -p processiq
```

---

### Step 6 — Set app base URL

After the first deploy, retrieve the app URL and redeploy to wire follow-up links correctly:

```bash
# Get the URL
databricks apps get processiq -p processiq

# Redeploy with it
databricks bundle deploy --target prod \
  --var "app_base_url=https://<app-url>.databricksapps.com" \
  -p processiq
```

---

### Step 7 — Verify

```bash
databricks apps get processiq -p processiq
# status.state → RUNNING
```

Visit your app URL. The extraction pipeline runs automatically every 30 minutes.

---

## Targets

| Target | Catalog | App name | Warehouse size |
|--------|---------|----------|---------------|
| `dev` *(default)* | `process_intelligence_dev` | `processiq-dev` | 2X-Small |
| `staging` | `process_intelligence_staging` | `processiq-staging` | 2X-Small |
| `prod` | `process_intelligence` | `processiq` | Small |

## Resources created by the bundle

| Resource | Purpose |
|----------|---------|
| SQL Warehouse | Statement Execution API + Genie queries |
| `processiq_setup` job | DDL: catalog, schemas, tables, volume |
| `processiq_agent_bricks` job | Genie Space creation + KA/MAS tile discovery |
| `processiq_extraction` job | Interview → structured steps (every 30 min) |
| Databricks App | Full-stack web app on port 8000 |

## Configurable variables

All can be overridden with `--var "key=value"` at deploy time:

| Variable | Default | Description |
|----------|---------|-------------|
| `catalog` | `process_intelligence` | Unity Catalog catalog name |
| `app_name` | `processiq` | Databricks App name |
| `warehouse_name` | `ProcessIQ Warehouse` | SQL Warehouse display name |
| `warehouse_size` | `2X-Small` | Warehouse cluster size |
| `serving_endpoint` | `databricks-claude-sonnet-4-5` | Foundation model for interviews |
| `ka_endpoint_name` | *(empty)* | KA serving endpoint — set after Step 4 |
| `ka_tile_id` | *(empty)* | KA tile UUID — set after Step 4 |
| `genie_space_id` | *(empty)* | Genie Space ID — auto-set by Step 5 |
| `app_base_url` | *(empty)* | Public app URL — set after Step 6 |

---

## Local development

```bash
# Backend
pip install -r requirements.txt
export DATABRICKS_CONFIG_PROFILE=processiq
export CATALOG=process_intelligence_dev
export SQL_WAREHOUSE_ID=<warehouse-id>
uvicorn backend.main:app --reload --port 8000

# Frontend (in a separate terminal)
cd frontend
npm install
npm run dev   # proxies /api → localhost:8000
```

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| **502 Bad Gateway** | App not on port 8000. Check logs: `databricks apps logs processiq -p processiq` |
| **SQL PERMISSION_DENIED** | Warehouse not yet granted to app SP — bundle resource binding handles this automatically |
| **KA status UNKNOWN** | KA endpoint still provisioning — wait 2–5 min after creation |
| **Genie query FAILED** | `SQL_WAREHOUSE_ID` missing or warehouse stopped — check env vars |
| **Coverage heatmap all 0%** | Hard-refresh the browser (Cmd+Shift+R) to bust asset cache |
