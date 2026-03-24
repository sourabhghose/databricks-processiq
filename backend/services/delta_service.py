import json
import logging
import os
import uuid
from datetime import datetime

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementParameterListItem, StatementState

logger = logging.getLogger(__name__)


class DeltaService:
    def __init__(self):
        self.w = WorkspaceClient()
        self.warehouse_id = os.environ["SQL_WAREHOUSE_ID"]
        self.catalog = os.environ.get("CATALOG", "process_intelligence")

    def _execute_sql(self, sql: str, params: list | None = None) -> list[dict]:
        sdk_params = None
        if params:
            # Replace positional ? placeholders with named :p0, :p1, ... params
            named_sql = sql
            for i in range(len(params)):
                named_sql = named_sql.replace("?", f":p{i}", 1)
            sql = named_sql
            sdk_params = [StatementParameterListItem(name=f"p{i}", value=str(v) if v is not None else None) for i, v in enumerate(params)]
        try:
            result = self.w.statement_execution.execute_statement(
                warehouse_id=self.warehouse_id,
                statement=sql,
                parameters=sdk_params,
                wait_timeout="50s",
            )
            if result.status.state != StatementState.SUCCEEDED:
                logger.error("SQL failed: %s — %s", result.status.state, result.status.error)
                return []
            if not result.manifest or not result.result:
                return []
            columns = [col.name for col in result.manifest.schema.columns]
            col_types = {col.name: (col.type_name.value if col.type_name else "") for col in result.manifest.schema.columns}
            rows = []
            for chunk in result.result.data_array or []:
                row = {}
                for col, val in zip(columns, chunk):
                    t = col_types.get(col, "")
                    if val is None:
                        row[col] = None
                    elif t in ("FLOAT", "DOUBLE", "DECIMAL", "REAL"):
                        try:
                            row[col] = float(val)
                        except (ValueError, TypeError):
                            row[col] = val
                    elif t in ("INT", "INTEGER", "BIGINT", "SMALLINT", "LONG"):
                        try:
                            row[col] = int(val)
                        except (ValueError, TypeError):
                            row[col] = val
                    elif t == "BOOLEAN":
                        row[col] = val in (True, "true", "True", "1")
                    else:
                        row[col] = val
                rows.append(row)
            return rows
        except Exception as e:
            error_msg = str(e)
            if "TABLE_OR_VIEW_NOT_FOUND" in error_msg or "SCHEMA_NOT_FOUND" in error_msg:
                logger.warning("Table not found, returning empty: %s", error_msg[:200])
                return []
            raise

    def write_interview_turn(
        self,
        session_id: str,
        process_id: str,
        process_name: str,
        sme_email: str,
        sme_role: str,
        user_message: str,
        agent_message: str,
        interview_complete: bool = False,
    ) -> None:
        sql = f"""
        INSERT INTO {self.catalog}.raw.interviews
        (session_id, process_id, process_name, sme_email, sme_role,
         user_message, agent_message, timestamp, interview_complete)
        VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP(), ?)
        """
        self._execute_sql(sql, [
            session_id, process_id, process_name, sme_email, sme_role,
            user_message, agent_message, str(interview_complete).lower(),
        ])

    def mark_interview_complete(self, session_id: str) -> None:
        sql = f"""
        UPDATE {self.catalog}.raw.interviews
        SET interview_complete = TRUE
        WHERE session_id = ? AND interview_complete = FALSE
        """
        self._execute_sql(sql, [session_id])

    def get_sessions(self) -> list[dict]:
        sql = f"""
        SELECT
            session_id,
            process_name,
            sme_email,
            CASE WHEN MAX(CAST(interview_complete AS INT)) = 1
                 THEN 'complete' ELSE 'in_progress' END AS status,
            MIN(timestamp) AS created_at,
            COALESCE(s.step_count, 0) AS step_count
        FROM {self.catalog}.raw.interviews i
        LEFT JOIN (
            SELECT session_id AS sid, COUNT(*) AS step_count
            FROM {self.catalog}.structured.steps
            GROUP BY session_id
        ) s ON i.session_id = s.sid
        GROUP BY session_id, process_name, sme_email, s.step_count
        ORDER BY MIN(timestamp) DESC
        """
        return self._execute_sql(sql)

    def get_steps(
        self,
        process_name: str | None = None,
        confidence: str | None = None,
        needs_followup_only: bool = False,
    ) -> list[dict]:
        conditions = []
        params = []
        if process_name:
            conditions.append("process_name = ?")
            params.append(process_name)
        if confidence:
            conditions.append("confidence = ?")
            params.append(confidence)
        if needs_followup_only:
            conditions.append("needs_followup = TRUE")
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"""
        SELECT * FROM {self.catalog}.structured.steps
        {where}
        ORDER BY process_name, step_number
        """
        return self._execute_sql(sql, params if params else None)

    def get_steps_for_process_map(self, process_name: str) -> list[dict]:
        sql = f"""
        SELECT step_number, step_description, step_owner, step_type,
               system_used, is_decision_point, decision_condition,
               exception_path, handoff_to, regulatory_checkpoint, confidence
        FROM {self.catalog}.structured.steps
        WHERE process_name = ?
        ORDER BY step_number
        """
        return self._execute_sql(sql, [process_name])

    def get_gaps(self) -> list[dict]:
        sql = f"""
        SELECT process_name, step_number, step_description,
               source_sme_email, session_id,
               CASE
                 WHEN confidence = 'low' THEN 'Low confidence extraction'
                 WHEN step_owner IS NULL THEN 'Missing step owner'
                 WHEN system_used IS NULL THEN 'Missing system used'
                 WHEN exception_path IS NULL THEN 'No exception path defined'
                 ELSE 'Needs follow-up'
               END AS gap_reason
        FROM {self.catalog}.structured.steps
        WHERE needs_followup = TRUE
           OR confidence IN ('low', 'medium')
           OR step_owner IS NULL
           OR system_used IS NULL
           OR exception_path IS NULL
        ORDER BY process_name, step_number
        """
        return self._execute_sql(sql)

    def get_coverage_data(self) -> list[dict]:
        sql = f"""
        WITH process_stats AS (
            SELECT
                process_name,
                COUNT(*) AS total_steps,
                SUM(CASE WHEN step_number = 1 AND step_description IS NOT NULL THEN 1 ELSE 0 END) AS has_trigger,
                SUM(CASE WHEN step_owner IS NOT NULL THEN 1 ELSE 0 END) AS owners_filled,
                SUM(CASE WHEN system_used IS NOT NULL THEN 1 ELSE 0 END) AS systems_filled,
                SUM(CASE WHEN is_decision_point = TRUE THEN 1 ELSE 0 END) AS has_decision,
                SUM(CASE WHEN exception_path IS NOT NULL THEN 1 ELSE 0 END) AS exceptions_filled,
                SUM(CASE WHEN handoff_to IS NOT NULL THEN 1 ELSE 0 END) AS has_handoff
            FROM {self.catalog}.structured.steps
            GROUP BY process_name
        )
        SELECT process_name, dimension, coverage FROM (
            SELECT process_name, 'TRIGGER' AS dimension,
                   CASE WHEN has_trigger > 0 THEN 1.0 ELSE 0.0 END AS coverage
            FROM process_stats
            UNION ALL
            SELECT process_name, 'STEPS',
                   CASE WHEN total_steps >= 3 THEN 1.0
                        WHEN total_steps >= 1 THEN 0.5 ELSE 0.0 END
            FROM process_stats
            UNION ALL
            SELECT process_name, 'OWNERS',
                   CASE WHEN CAST(owners_filled AS DOUBLE) / total_steps >= 0.75 THEN 1.0
                        WHEN CAST(owners_filled AS DOUBLE) / total_steps >= 0.25 THEN 0.5
                        ELSE 0.0 END
            FROM process_stats
            UNION ALL
            SELECT process_name, 'SYSTEMS',
                   CASE WHEN CAST(systems_filled AS DOUBLE) / total_steps >= 0.75 THEN 1.0
                        WHEN CAST(systems_filled AS DOUBLE) / total_steps >= 0.25 THEN 0.5
                        ELSE 0.0 END
            FROM process_stats
            UNION ALL
            SELECT process_name, 'DECISIONS',
                   CASE WHEN has_decision > 0 THEN 1.0
                        WHEN total_steps > 0 THEN 0.5 ELSE 0.0 END
            FROM process_stats
            UNION ALL
            SELECT process_name, 'EXCEPTIONS',
                   CASE WHEN CAST(exceptions_filled AS DOUBLE) / total_steps >= 0.75 THEN 1.0
                        WHEN CAST(exceptions_filled AS DOUBLE) / total_steps >= 0.25 THEN 0.5
                        ELSE 0.0 END
            FROM process_stats
            UNION ALL
            SELECT process_name, 'HANDOFFS',
                   CASE WHEN has_handoff > 0 THEN 1.0 ELSE 0.0 END
            FROM process_stats
        )
        ORDER BY process_name, dimension
        """
        return self._execute_sql(sql)

    def get_partial_context_structured(self, process_name: str) -> str:
        steps = self.get_steps_for_process_map(process_name)
        if not steps:
            return ""
        lines = [f"Previously extracted steps for '{process_name}':"]
        for s in steps:
            lines.append(
                f"  Step {s.get('step_number')}: {s.get('step_description')} "
                f"(owner: {s.get('step_owner', 'unknown')}, "
                f"system: {s.get('system_used', 'unknown')}, "
                f"confidence: {s.get('confidence', 'unknown')})"
            )
        return "\n".join(lines)

    def write_followups(self, followups: list[dict]) -> None:
        for f in followups:
            fid = f.get("followup_id", str(uuid.uuid4()))
            sql = f"""
            INSERT INTO {self.catalog}.structured.followups
            (followup_id, session_id, process_id, process_name, sme_email,
             gap_reason, followup_url, email_subject, email_body, created_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP(), 'pending')
            """
            self._execute_sql(sql, [
                fid,
                f.get("session_id", ""),
                f.get("process_id", ""),
                f.get("process_name", ""),
                f.get("sme_email", ""),
                f.get("gap_reason", ""),
                f.get("followup_url", ""),
                f.get("email_subject", ""),
                f.get("email_body", ""),
            ])

    def get_followups(self) -> list[dict]:
        sql = f"""
        SELECT followup_id, process_name, sme_email, gap_reason,
               followup_url, status
        FROM {self.catalog}.structured.followups
        ORDER BY created_at DESC
        """
        return self._execute_sql(sql)

    def get_distinct_processes(self) -> list[str]:
        sql = f"""
        SELECT DISTINCT process_name
        FROM {self.catalog}.raw.interviews
        ORDER BY process_name
        """
        rows = self._execute_sql(sql)
        return [r["process_name"] for r in rows]

    def get_conversation_history(self, session_id: str) -> list[dict]:
        sql = f"""
        SELECT user_message, agent_message, timestamp
        FROM {self.catalog}.raw.interviews
        WHERE session_id = ?
        ORDER BY timestamp ASC
        """
        return self._execute_sql(sql, [session_id])

    def reset_session_downstream(self, session_id: str) -> dict:
        """Delete extracted steps, followups and mark interview incomplete for re-editing."""
        deleted_steps = self._execute_sql(
            f"SELECT COUNT(*) as cnt FROM {self.catalog}.structured.steps WHERE session_id = ?",
            [session_id]
        )
        step_count = int((deleted_steps[0].get("cnt") or 0)) if deleted_steps else 0

        self._execute_sql(
            f"DELETE FROM {self.catalog}.structured.steps WHERE session_id = ?",
            [session_id]
        )
        self._execute_sql(
            f"DELETE FROM {self.catalog}.structured.followups WHERE session_id = ?",
            [session_id]
        )
        self._execute_sql(
            f"UPDATE {self.catalog}.raw.interviews SET interview_complete = FALSE WHERE session_id = ?",
            [session_id]
        )
        return {"steps_deleted": step_count}

    def get_process_id(self, process_name: str) -> str | None:
        sql = f"""
        SELECT DISTINCT process_id FROM {self.catalog}.raw.interviews
        WHERE process_name = ? LIMIT 1
        """
        rows = self._execute_sql(sql, [process_name])
        return rows[0]["process_id"] if rows else None

    def get_risk_scores(self) -> list[dict]:
        sql = f"""
        WITH risk_factors AS (
            SELECT
                process_name,
                COUNT(*) AS total_steps,
                COUNT(DISTINCT source_sme_email) AS sme_count,
                COUNT(DISTINCT session_id) AS session_count,
                SUM(CASE WHEN confidence = 'low' THEN 1 ELSE 0 END) AS low_confidence_steps,
                SUM(CASE WHEN confidence = 'medium' THEN 1 ELSE 0 END) AS medium_confidence_steps,
                SUM(CASE WHEN step_owner IS NULL THEN 1 ELSE 0 END) AS missing_owners,
                SUM(CASE WHEN system_used IS NULL THEN 1 ELSE 0 END) AS missing_systems,
                SUM(CASE WHEN is_decision_point = TRUE THEN 1 ELSE 0 END) AS decision_count,
                SUM(CASE WHEN exception_path IS NOT NULL THEN 1 ELSE 0 END) AS exception_count,
                SUM(CASE WHEN handoff_to IS NOT NULL THEN 1 ELSE 0 END) AS handoff_count,
                SUM(CASE WHEN regulatory_checkpoint = TRUE THEN 1 ELSE 0 END) AS regulatory_count,
                SUM(CASE WHEN needs_followup = TRUE THEN 1 ELSE 0 END) AS followup_count
            FROM {self.catalog}.structured.steps
            GROUP BY process_name
        )
        SELECT
            process_name,
            total_steps,
            sme_count,
            session_count,
            low_confidence_steps,
            medium_confidence_steps,
            missing_owners,
            missing_systems,
            decision_count,
            exception_count,
            handoff_count,
            regulatory_count,
            followup_count,
            CAST(
                CASE WHEN sme_count = 1 THEN 30 ELSE CASE WHEN sme_count = 2 THEN 10 ELSE 0 END END +
                CASE WHEN CAST(low_confidence_steps AS DOUBLE) / total_steps > 0.3 THEN 30
                     WHEN CAST(low_confidence_steps AS DOUBLE) / total_steps > 0.1 THEN 15
                     ELSE 0 END +
                CASE WHEN CAST(missing_owners AS DOUBLE) / total_steps > 0.5 THEN 20
                     WHEN CAST(missing_owners AS DOUBLE) / total_steps > 0.2 THEN 10
                     ELSE 0 END +
                CASE WHEN exception_count = 0 THEN 15 ELSE 0 END +
                CASE WHEN regulatory_count > 0 AND exception_count = 0 THEN 5 ELSE 0 END +
                CASE WHEN CAST(followup_count AS DOUBLE) / total_steps > 0.4 THEN 10 ELSE 0 END
            AS INT) AS risk_score
        FROM risk_factors
        ORDER BY risk_score DESC
        """
        return self._execute_sql(sql)

    def get_sme_coverage(self) -> list[dict]:
        sql = f"""
        SELECT
            source_sme_email,
            process_name,
            COUNT(*) AS steps_contributed,
            COUNT(DISTINCT session_id) AS session_count,
            SUM(CASE WHEN confidence = 'high' THEN 1 ELSE 0 END) AS high_confidence_steps,
            ROUND(CAST(SUM(CASE WHEN confidence = 'high' THEN 1 ELSE 0 END) AS DOUBLE) / COUNT(*) * 100, 1) AS pct_high_confidence
        FROM {self.catalog}.structured.steps
        GROUP BY source_sme_email, process_name
        ORDER BY source_sme_email, steps_contributed DESC
        """
        return self._execute_sql(sql)

    def get_enriched_gaps(self) -> list[dict]:
        sql = f"""
        WITH process_totals AS (
            SELECT process_name, COUNT(*) AS total_steps
            FROM {self.catalog}.structured.steps
            GROUP BY process_name
        ),
        raw_gaps AS (
            SELECT
                s.process_name,
                s.step_number,
                s.step_description,
                s.source_sme_email,
                s.session_id,
                s.confidence,
                s.needs_followup,
                CASE
                    WHEN s.confidence = 'low' THEN 'Low confidence extraction'
                    WHEN s.step_owner IS NULL THEN 'Missing step owner'
                    WHEN s.system_used IS NULL THEN 'Missing system used'
                    WHEN s.exception_path IS NULL THEN 'No exception path defined'
                    ELSE 'Needs follow-up'
                END AS gap_reason,
                CASE
                    WHEN s.confidence = 'low' THEN 3
                    WHEN s.confidence = 'medium' THEN 2
                    ELSE 1
                END AS confidence_weight
            FROM {self.catalog}.structured.steps s
            WHERE s.needs_followup = TRUE
               OR s.confidence IN ('low', 'medium')
               OR s.step_owner IS NULL
               OR s.system_used IS NULL
               OR s.exception_path IS NULL
        )
        SELECT
            g.process_name,
            g.step_number,
            g.step_description,
            g.source_sme_email,
            g.session_id,
            g.gap_reason,
            g.confidence,
            CAST(
                g.confidence_weight * 20 +
                CASE WHEN g.gap_reason = 'Low confidence extraction' THEN 30
                     WHEN g.gap_reason = 'Missing step owner' THEN 20
                     WHEN g.gap_reason = 'No exception path defined' THEN 15
                     ELSE 10 END +
                CAST(100 AS DOUBLE) / COALESCE(p.total_steps, 10)
            AS INT) AS priority_score
        FROM raw_gaps g
        LEFT JOIN process_totals p ON g.process_name = p.process_name
        ORDER BY priority_score DESC, g.process_name, g.step_number
        """
        return self._execute_sql(sql)
