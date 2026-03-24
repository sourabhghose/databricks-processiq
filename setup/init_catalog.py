"""
Create all Unity Catalog objects for the AusNet Process Intelligence Platform.
Run once before anything else.

Usage:
    python setup/init_catalog.py --profile <databricks_profile> --warehouse-id <id>

Or run as a Databricks notebook using spark.sql().
"""
import argparse
import logging
import os
import sys

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CATALOG = os.environ.get("CATALOG", "process_intelligence")

DDL_STATEMENTS = [
    f"CREATE CATALOG IF NOT EXISTS {CATALOG}",
    f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.raw",
    f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.structured",
    f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.models",
    f"""
    CREATE TABLE IF NOT EXISTS {CATALOG}.raw.interviews (
        session_id         STRING,
        process_id         STRING,
        process_name       STRING,
        sme_email          STRING,
        sme_role           STRING,
        user_message       STRING,
        agent_message      STRING,
        timestamp          TIMESTAMP,
        interview_complete BOOLEAN
    )
    TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {CATALOG}.structured.steps (
        process_id            STRING,
        process_name          STRING,
        step_number           INT,
        step_description      STRING,
        step_owner            STRING,
        step_type             STRING,
        system_used           STRING,
        is_decision_point     BOOLEAN,
        decision_condition    STRING,
        exception_path        STRING,
        handoff_to            STRING,
        regulatory_checkpoint BOOLEAN,
        confidence            STRING,
        source_sme_email      STRING,
        session_id            STRING,
        needs_followup        BOOLEAN,
        extracted_at          TIMESTAMP
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {CATALOG}.structured.followups (
        followup_id   STRING,
        session_id    STRING,
        process_id    STRING,
        process_name  STRING,
        sme_email     STRING,
        gap_reason    STRING,
        followup_url  STRING,
        email_subject STRING,
        email_body    STRING,
        created_at    TIMESTAMP,
        status        STRING
    )
    """,
    f"CREATE VOLUME IF NOT EXISTS {CATALOG}.raw.documents",
]


def run(warehouse_id: str, profile: str | None = None):
    kwargs = {}
    if profile:
        kwargs["profile"] = profile
    w = WorkspaceClient(**kwargs)

    for ddl in DDL_STATEMENTS:
        stmt = ddl.strip()
        if not stmt:
            continue
        logger.info("Executing: %s", stmt[:100] + "..." if len(stmt) > 100 else stmt)
        try:
            result = w.statement_execution.execute_statement(
                warehouse_id=warehouse_id,
                statement=stmt,
                wait_timeout="50s",
            )
            if result.status.state == StatementState.SUCCEEDED:
                logger.info("  ✓ Success")
            else:
                logger.error("  ✗ Failed: %s", result.status.error)
        except Exception as e:
            logger.error("  ✗ Error: %s", e)

    logger.info("Catalog setup complete for %s", CATALOG)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--warehouse-id", required=True)
    parser.add_argument("--profile", default=None)
    args = parser.parse_args()
    run(args.warehouse_id, args.profile)
