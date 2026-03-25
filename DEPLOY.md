# ProcessIQ — Deployment Guide

End-to-end guide for deploying ProcessIQ on a fresh Databricks workspace.

## Prerequisites

- Databricks CLI `>= 0.240` — [install](https://docs.databricks.com/en/dev-tools/cli/install.html)
- Python `>= 3.11`
- A workspace with **Mosaic AI** (Agent Bricks) enabled

## Step 1 — Authenticate

```bash
databricks auth login --host <your-workspace-url> --profile processiq-prod
```

## Step 2 — Configure target variables

Create a variable overrides file for your target (optional — defaults are sensible):

```bash
# Example: custom catalog name or app name for prod
export DAB_VAR_CATALOG=my_company_process_intel
export DAB_VAR_APP_NAME=processiq
```

Or pass inline:
```bash
databricks bundle deploy --target prod --var "catalog=my_company_process_intel" -p processiq-prod
```

## Step 3 — Deploy infrastructure

This creates the SQL Warehouse, the Databricks App, and registers all Jobs:

```bash
databricks bundle deploy --target prod -p processiq-prod
```

## Step 4 — Run catalog setup

Creates the Unity Catalog objects (idempotent — safe to re-run):

```bash
databricks bundle run processiq_setup --target prod -p processiq-prod
```

Wait for the job to complete (`✓ Run succeeded`).

## Step 5 — Create Knowledge Assistant (UI)

The KA tile must be created via the Databricks UI:

1. Go to **Mosaic AI → Agent Bricks → Create tile → Knowledge Assistant**
2. Set **Volume path**: `/Volumes/<catalog>/raw/documents`
3. Set **Name**: `ProcessIQ Knowledge Base`
4. Click **Create** and wait for status → **ONLINE** (2–5 min)

Once online, note the tile ID and endpoint name from the tile detail page.

## Step 6 — Run Agent Bricks setup

Discovers the KA tile, creates the Genie Space, and patches your deployment:

```bash
databricks bundle run processiq_agent_bricks --target prod -p processiq-prod
```

This script will print a summary. If the KA tile wasn't found, complete Step 5 first.

## Step 7 — Update KA variables (if not auto-patched)

If `init_agent_bricks.py` found the KA tile, it already patched `app.yaml`. Otherwise set manually:

```bash
databricks bundle deploy --target prod \
  --var "ka_endpoint_name=ka-<id>-endpoint" \
  --var "ka_tile_id=<tile-uuid>" \
  --var "genie_space_id=<space-id>" \
  -p processiq-prod
```

## Step 8 — Get app URL and set APP_BASE_URL

After first deploy, retrieve the app URL:

```bash
databricks apps get ${var.app_name} -p processiq-prod
```

Then redeploy with the URL:

```bash
databricks bundle deploy --target prod \
  --var "app_base_url=https://<app-url>.databricksapps.com" \
  -p processiq-prod
```

## Step 9 — Verify

```bash
databricks apps get ${var.app_name} -p processiq-prod
# status.state should be: RUNNING
```

Then visit your app URL. The extraction pipeline runs every 30 minutes automatically.

---

## Targets

| Target | Catalog | App Name | Warehouse |
|--------|---------|----------|-----------|
| `dev` (default) | `process_intelligence_dev` | `processiq-dev` | 2X-Small |
| `staging` | `process_intelligence_staging` | `processiq-staging` | 2X-Small |
| `prod` | `process_intelligence` | `processiq` | Small |

## Resources created

| Resource | Type | Purpose |
|----------|------|---------|
| SQL Warehouse | `sql_warehouses.processiq_warehouse` | Genie queries + Statement Execution API |
| Catalog Setup Job | `jobs.processiq_setup` | DDL: catalog, schemas, tables, volume |
| Agent Bricks Job | `jobs.processiq_agent_bricks` | Genie Space creation + KA/MAS discovery |
| Extraction Job | `jobs.processiq_extraction` | Interview → structured steps (every 30 min) |
| Databricks App | `apps.processiq_app` | Full-stack web app |

## Unity Catalog objects

All created by the `processiq_setup` job:

```
<catalog>/
  raw/
    interviews          # raw SME conversation turns
  structured/
    steps               # extracted process steps
    followups           # generated follow-up actions
  models/
    (reserved for future fine-tuning artifacts)
  Volumes/
    raw/
      documents/        # interview summaries for KA indexing
```

## Troubleshooting

**502 Bad Gateway** — App not listening on port 8000. Check `databricks apps logs <name>`.

**SQL Warehouse PERMISSION_DENIED** — App service principal not granted warehouse access. The bundle's `resources` section in `app.yml` handles this automatically.

**KA status UNKNOWN** — KA endpoint not yet ONLINE. Wait 2–5 min after creation.

**Genie FAILED** — Check that `SQL_WAREHOUSE_ID` is set and the warehouse is running.
