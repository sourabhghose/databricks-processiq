"""
supervisor_agent.py
===================
Thin standalone wrapper around the Agent Bricks Supervisor Agent (MAS)
endpoint.  Used by jobs/extraction_job.py and available as a standalone
module independent of the FastAPI backend.

The MAS orchestrates:
  • process_knowledge  – KA tile: looks up SOPs and prior interview summaries
  • structured_data    – Genie Space: queries structured.steps / followups via SQL
  • interview_agent    – Model Serving endpoint: generates follow-up questions

Authentication
--------------
Uses the same pattern as the backend: databricks.sdk.core.Config() auto-detects
credentials from env vars (DATABRICKS_CLIENT_ID / SECRET on Databricks Apps) or
the CLI profile (DATABRICKS_CONFIG_PROFILE for local runs).
"""

import logging
import os

from databricks.sdk.core import Config
from openai import OpenAI

logger = logging.getLogger(__name__)


def _build_client() -> OpenAI:
    cfg = Config()
    token = cfg.authenticate().get("Authorization", "").removeprefix("Bearer ")
    host = cfg.host.rstrip("/")
    return OpenAI(base_url=f"{host}/serving-endpoints", api_key=token)


class SupervisorAgent:
    """Standalone MAS wrapper for use in extraction jobs and scripts."""

    def __init__(self):
        self.client = _build_client()
        self.mas_endpoint = os.environ.get("MAS_ENDPOINT_NAME", "")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run_gap_analysis(self, process_name: str) -> dict:
        """Analyze a specific process for gaps via the MAS endpoint."""
        if not self.mas_endpoint:
            return {"analysis": "MAS endpoint not configured", "gaps_found": 0, "auto_resolved": 0}

        prompt = (
            f"Analyze the {process_name} process for gaps. "
            "Find all steps with low confidence, missing owners, missing systems, "
            "null exception paths, and unresolved follow-ups. "
            "Check SOPs for answers. Generate follow-ups for unresolved gaps."
        )
        return self._call(prompt, max_tokens=2048)

    def run_conflict_detection(self) -> dict:
        """Detect and resolve conflicts across all processes via the MAS endpoint."""
        if not self.mas_endpoint:
            return {"analysis": "MAS endpoint not configured", "conflicts_found": 0, "resolved": 0}

        prompt = (
            "Detect conflicts across all processes. Find steps where the same "
            "process_name and step_number have different descriptions from different "
            "SMEs. Check SOPs to resolve conflicts. Report unresolved ones."
        )
        return self._call(prompt, max_tokens=2048)

    def run_full_analysis(self, app_base_url: str) -> dict:
        """Combined gap + conflict analysis across all processes."""
        if not self.mas_endpoint:
            return {
                "analysis": "MAS endpoint not configured",
                "gaps_found": 0,
                "conflicts_found": 0,
                "auto_resolved": 0,
                "followups_generated": 0,
            }

        prompt = (
            "Run a complete gap analysis and conflict detection across all captured "
            f"processes. For unresolved gaps, generate follow-up interview URLs using "
            f"base URL: {app_base_url}. Return a structured summary with: total gaps "
            "found, auto-resolved gaps (with source citations), unresolved gaps with "
            "follow-up questions per SME, and any cross-SME conflicts."
        )
        return self._call(prompt, max_tokens=4096)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _call(self, prompt: str, max_tokens: int = 2048) -> dict:
        try:
            response = self.client.chat.completions.create(
                model=self.mas_endpoint,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.2,
            )
            return {"analysis": response.choices[0].message.content}
        except Exception as e:
            logger.error("MAS call failed: %s", e)
            return {"analysis": f"Error calling MAS endpoint: {e}"}
