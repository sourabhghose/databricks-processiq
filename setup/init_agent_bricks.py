"""
init_agent_bricks.py
====================
Run AFTER init_catalog.py and after uploading policy documents to the Volume.

What this script does
---------------------
1. Discovers existing Agent Brick tiles (KA, MAS) via GET /api/2.0/tiles
2. Attempts to create a Genie Space via the data-rooms API (fully automatable)
3. Prints clear instructions for any tiles that must be created via the Databricks UI
4. Auto-patches app.yaml with the discovered endpoint names

Agent Bricks creation status (as of 2026-03)
---------------------------------------------
  GET  /api/2.0/tiles               ✓ Works — lists existing tiles + endpoint names
  POST /api/2.0/knowledge-assistants ✗ Not available on all workspace tiers (UI only)
  POST /api/2.0/multi-agent-supervisors ✗ Not available on all workspace tiers (UI only)
  POST /api/2.0/data-rooms/         ✓ Works — Genie Space creation is fully automatable

Deployment flow for a fresh workspace
--------------------------------------
  1. python setup/init_catalog.py              # create catalog, schemas, tables, volume
  2. python setup/init_documents.py            # upload policy PDFs to volume
  3. [Databricks UI] Create Knowledge Assistant tile pointing at the volume
  4. [Optional] [Databricks UI] Create Supervisor Agent (MAS) tile
  5. python setup/init_agent_bricks.py         # discover tiles, create Genie, patch app.yaml
  6. databricks apps deploy ...                # deploy the app

Usage
-----
  export DATABRICKS_CONFIG_PROFILE=fe-vm-ausnet-process-intel
  export CATALOG=ausnet_process_intel_catalog
  export SQL_WAREHOUSE_ID=6a5047272445b0c3
  python setup/init_agent_bricks.py

Output
------
  Patches app.yaml in-place with correct KA_ENDPOINT_NAME, MAS_ENDPOINT_NAME,
  GENIE_SPACE_ID values. Prints a summary of what was found / what to do next.
"""

import json
import os
import re
import time
from pathlib import Path

import requests
from databricks.sdk import WorkspaceClient
from databricks.sdk.core import Config

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

CATALOG = os.environ.get("CATALOG", "ausnet_process_intel_catalog")
WAREHOUSE_ID = os.environ.get("SQL_WAREHOUSE_ID", "6a5047272445b0c3")
PROFILE = os.environ.get("DATABRICKS_CONFIG_PROFILE", "fe-vm-ausnet-process-intel")
APP_YAML = Path(__file__).parent.parent / "app.yaml"

_cfg = Config(profile=PROFILE)


def _headers() -> dict:
    token = _cfg.authenticate().get("Authorization", "Bearer <token>")
    return {"Authorization": token, "Content-Type": "application/json"}


def _host() -> str:
    return _cfg.host.rstrip("/")


def _get(path: str, params: dict = None) -> dict:
    r = requests.get(f"{_host()}{path}", headers=_headers(),
                     params=params or {}, timeout=30)
    r.raise_for_status()
    return r.json()


def _post(path: str, body: dict) -> dict:
    r = requests.post(f"{_host()}{path}", headers=_headers(),
                      json=body, timeout=60)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------------------
# Tile discovery — GET /api/2.0/tiles (works on all workspace tiers)
# ---------------------------------------------------------------------------

def list_all_tiles() -> list[dict]:
    """Return all Agent Brick tiles in this workspace."""
    tiles = []
    params = {}
    while True:
        resp = _get("/api/2.0/tiles", params)
        tiles.extend(resp.get("tiles", []))
        next_token = resp.get("next_page_token")
        if not next_token:
            break
        params["page_token"] = next_token
    return tiles


def find_tile(tiles: list[dict], tile_type: str, name_contains: str = "") -> dict | None:
    """Find a tile by type and optional name substring."""
    for t in tiles:
        if t.get("tile_type") != tile_type:
            continue
        if name_contains and name_contains.lower() not in t.get("name", "").lower():
            continue
        return t
    return None


# ---------------------------------------------------------------------------
# Genie Space — POST /api/2.0/data-rooms/ (fully automatable)
# ---------------------------------------------------------------------------

def create_or_find_genie(display_name: str, table_names: list,
                          warehouse_id: str, description: str = "",
                          sample_questions: list = None) -> str:
    """Create a Genie Space if it doesn't exist. Returns space_id."""
    # Check if already exists
    try:
        resp = _get("/api/2.0/data-rooms")
        for dr in resp.get("data_rooms", []):
            if dr.get("display_name") == display_name:
                space_id = dr["space_id"]
                print(f"  Found existing Genie space: {space_id}")
                return space_id
    except Exception:
        pass

    payload = {
        "display_name": display_name,
        "description": description,
        "warehouse_id": warehouse_id,
        "table_identifiers": table_names,
        "run_as_type": "VIEWER",
    }
    result = _post("/api/2.0/data-rooms/", payload)
    space_id = result.get("space_id", "")
    print(f"  Created Genie space: {space_id}")

    if sample_questions and space_id:
        for q in sample_questions:
            try:
                _post(f"/api/2.0/data-rooms/{space_id}/curated-questions", {
                    "question_text": q,
                    "question_type": "SAMPLE_QUESTION",
                })
            except Exception:
                pass

    return space_id


# ---------------------------------------------------------------------------
# app.yaml patching
# ---------------------------------------------------------------------------

def patch_app_yaml(updates: dict[str, str]) -> None:
    """Update env var values in app.yaml in-place."""
    content = APP_YAML.read_text()
    for key, value in updates.items():
        # Match: - name: KEY\n    value: "old"
        pattern = rf'(- name: {re.escape(key)}\n\s+value: ")[^"]*(")'
        replacement = rf'\g<1>{value}\g<2>'
        new_content, count = re.subn(pattern, replacement, content)
        if count:
            content = new_content
            print(f"  ✓ Patched {key} = {value}")
        else:
            print(f"  ✗ {key} not found in app.yaml — add manually")
    APP_YAML.write_text(content)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

print("=" * 60)
print("Process Intelligence — Agent Bricks Setup")
print(f"Workspace: {_host()}")
print(f"Catalog:   {CATALOG}")
print("=" * 60)
print()

# --- Step 1: Discover existing tiles ---
print("Step 1: Discovering existing Agent Brick tiles …")
try:
    tiles = list_all_tiles()
    print(f"  Found {len(tiles)} tile(s):")
    for t in tiles:
        print(f"    [{t['tile_type']}] {t['name']} → {t.get('serving_endpoint_name', 'no endpoint')}")
except Exception as e:
    print(f"  ✗ Failed to list tiles: {e}")
    tiles = []
print()

# --- Step 2: Find KA ---
print("Step 2: Knowledge Assistant (KA) …")
ka_tile = find_tile(tiles, "KA")
ka_endpoint = ""
ka_tile_id = ""

if ka_tile:
    ka_tile_id = ka_tile["tile_id"]
    ka_endpoint = ka_tile.get("serving_endpoint_name", f"ka-{ka_tile_id.split('-')[0]}-endpoint")
    print(f"  ✓ Found: {ka_tile['name']}")
    print(f"    tile_id:  {ka_tile_id}")
    print(f"    endpoint: {ka_endpoint}")
else:
    print("  ✗ No KA tile found.")
    print()
    print("  ──────────────────────────────────────────────────")
    print("  MANUAL STEP REQUIRED: Create a Knowledge Assistant")
    print("  ──────────────────────────────────────────────────")
    print(f"  1. Go to: {_host()}")
    print("  2. Navigate to: Mosaic AI → Agent Bricks → Create tile")
    print("  3. Select: Knowledge Assistant")
    print(f"  4. Volume path: /Volumes/{CATALOG}/raw/documents")
    print("  5. Name: AusNet_Process_Knowledge_Base")
    print("  6. Wait for status: ONLINE (2–5 minutes)")
    print("  7. Re-run this script once the tile is created.")
    print()
print()

# --- Step 3: Genie Space ---
print("Step 3: Genie Space …")
genie_space_id = ""
try:
    genie_space_id = create_or_find_genie(
        display_name="Process Intelligence Explorer",
        table_names=[
            f"{CATALOG}.structured.steps",
            f"{CATALOG}.structured.followups",
            f"{CATALOG}.raw.interviews",
        ],
        warehouse_id=WAREHOUSE_ID,
        description=(
            "Explore captured process knowledge via natural language. "
            "Ask about process steps, gaps, confidence levels, and interview history."
        ),
        sample_questions=[
            "Which processes have the most low-confidence steps?",
            "Show me all steps where system_used contains SAP",
            "How many interviews are complete vs in progress?",
            "Find all steps that need follow-up for the Meter Connection process",
            "What is the average number of steps per process?",
            "Show all regulatory checkpoint steps across all processes",
        ],
    )
except Exception as e:
    print(f"  ✗ Genie creation failed: {e}")
    # Try to use existing from app.yaml
    existing = re.search(r'GENIE_SPACE_ID.*?value:\s*"([^"]+)"', APP_YAML.read_text())
    if existing:
        genie_space_id = existing.group(1)
        print(f"  Using existing from app.yaml: {genie_space_id}")
print()

# --- Step 4: Supervisor Agent ---
print("Step 4: Supervisor Agent (MAS) …")
mas_tile = find_tile(tiles, "MAS")
mas_endpoint = ""
mas_tile_id = ""

if mas_tile:
    mas_tile_id = mas_tile["tile_id"]
    mas_endpoint = mas_tile.get("serving_endpoint_name", f"mas-{mas_tile_id.split('-')[0]}-endpoint")
    print(f"  ✓ Found: {mas_tile['name']}")
    print(f"    tile_id:  {mas_tile_id}")
    print(f"    endpoint: {mas_endpoint}")
else:
    print("  ℹ No MAS tile found (optional — app works without it).")
    print("    To create: Mosaic AI → Agent Bricks → Create tile → Supervisor Agent")
    print(f"    Add agents: KA tile '{ka_tile['name'] if ka_tile else 'your KA'}' + Genie space")
print()

# --- Step 5: Patch app.yaml ---
print("Step 5: Patching app.yaml …")
updates = {}
if ka_endpoint:
    updates["KA_ENDPOINT_NAME"] = ka_endpoint
if ka_tile_id:
    updates["KA_TILE_ID"] = ka_tile_id
if genie_space_id:
    updates["GENIE_SPACE_ID"] = genie_space_id
if mas_endpoint:
    updates["MAS_ENDPOINT_NAME"] = mas_endpoint
if mas_tile_id:
    updates["MAS_TILE_ID"] = mas_tile_id

if updates:
    patch_app_yaml(updates)
else:
    print("  Nothing to patch — create tiles first.")
print()

# --- Summary ---
print("=" * 60)
print("Summary")
print("=" * 60)
all_ready = bool(ka_endpoint and genie_space_id)
print(f"  KA endpoint:    {ka_endpoint or '⚠ MISSING — create KA tile in UI'}")
print(f"  Genie space:    {genie_space_id or '⚠ MISSING — check Genie creation error'}")
print(f"  MAS endpoint:   {mas_endpoint or '(optional — not configured)'}")
print()
if all_ready:
    print("✓ All required components ready. Deploy the app:")
    print(f"  databricks apps deploy ausnet-process-intel \\")
    print(f"    --source-code-path /Workspace/Users/sourabh.ghose@databricks.com/process-intelligence \\")
    print(f"    --profile {PROFILE}")
else:
    print("⚠ Complete the manual steps above, then re-run this script before deploying.")
