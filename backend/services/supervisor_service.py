import logging
import os

from backend.services.delta_service import DeltaService

logger = logging.getLogger(__name__)


class SupervisorService:
    """Thin wrapper calling the Agent Bricks MAS endpoint."""

    def __init__(self, delta_service: DeltaService):
        self.delta = delta_service
        self.mas_endpoint = os.environ.get("MAS_ENDPOINT_NAME", "")

    def _get_client(self):
        from backend.services import get_openai_client
        return get_openai_client()

    async def run_gap_analysis(self, process_name: str) -> dict:
        steps = self.delta.get_steps(process_name=None if process_name == "all processes" else process_name)
        gaps = self.delta.get_gaps()

        if not steps:
            return {"analysis": "No process steps found in the database. Please complete at least one interview first.", "gaps_found": 0, "auto_resolved": 0}

        steps_text = "\n".join(
            f"- [{s.get('process_name')}] Step {s.get('step_number')}: {s.get('step_description')} "
            f"(owner: {s.get('step_owner') or 'MISSING'}, system: {s.get('system_used') or 'MISSING'}, "
            f"confidence: {s.get('confidence')}, needs_followup: {s.get('needs_followup')})"
            for s in steps
        )
        gaps_text = "\n".join(
            f"- [{g.get('process_name')}] Step {g.get('step_number')}: {g.get('step_description')} — {g.get('gap_reason')}"
            for g in gaps
        ) if gaps else "No explicit gaps flagged."

        prompt = f"""You are a process quality analyst. Analyze the following extracted process steps and identify gaps.

EXTRACTED STEPS:
{steps_text}

FLAGGED GAPS:
{gaps_text}

Provide a structured gap analysis covering:
1. Steps with low/medium confidence that need verification
2. Missing step owners
3. Missing systems used
4. Steps with no exception path defined
5. Steps needing follow-up
6. Any process flow issues (missing start/end, broken sequences)

Be specific — reference the process name and step number for each gap."""

        try:
            response = self._get_client().chat.completions.create(
                model=self.mas_endpoint or os.environ.get("SERVING_ENDPOINT_NAME", "databricks-claude-sonnet-4-5"),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2048,
                temperature=0.2,
            )
            analysis = response.choices[0].message.content
            return {"analysis": analysis, "gaps_found": len(gaps), "auto_resolved": 0}
        except Exception as e:
            logger.error("MAS gap analysis failed: %s", e)
            return {"analysis": f"Error: {e}", "gaps_found": 0, "auto_resolved": 0}

    async def run_conflict_detection(self) -> dict:
        steps = self.delta.get_steps()
        if not steps:
            return {"analysis": "No steps data available for conflict detection.", "conflicts_found": 0, "resolved": 0}

        # Group by process_name + step_number to find duplicates
        from collections import defaultdict
        grouped: dict = defaultdict(list)
        for s in steps:
            key = f"{s.get('process_name')}|{s.get('step_number')}"
            grouped[key].append(s.get('step_description', ''))

        conflicts = {k: v for k, v in grouped.items() if len(v) > 1}
        if not conflicts:
            return {"analysis": "No conflicts detected — all process steps are consistent across SMEs.", "conflicts_found": 0, "resolved": 0}

        conflicts_text = "\n".join(
            f"- {k}: {v}" for k, v in conflicts.items()
        )
        prompt = f"""Detect and summarize conflicts in the following process steps where the same step number has multiple different descriptions from different SMEs:

{conflicts_text}

For each conflict, explain what the discrepancy is and suggest how it could be resolved."""

        try:
            response = self._get_client().chat.completions.create(
                model=self.mas_endpoint or os.environ.get("SERVING_ENDPOINT_NAME", "databricks-claude-sonnet-4-5"),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2048,
                temperature=0.2,
            )
            return {"analysis": response.choices[0].message.content, "conflicts_found": len(conflicts), "resolved": 0}
        except Exception as e:
            logger.error("MAS conflict detection failed: %s", e)
            return {"analysis": f"Error: {e}", "conflicts_found": 0, "resolved": 0}

    async def run_full_supervisor(self, app_base_url: str) -> dict:
        gap_result = await self.run_gap_analysis("all processes")
        conflict_result = await self.run_conflict_detection()
        return {
            "analysis": f"{gap_result['analysis']}\n\n{conflict_result['analysis']}",
            "gaps_found": gap_result["gaps_found"],
            "conflicts_found": conflict_result["conflicts_found"],
            "auto_resolved": gap_result["auto_resolved"],
            "followups_generated": 0,
        }
