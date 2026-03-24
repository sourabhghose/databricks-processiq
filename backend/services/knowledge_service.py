import logging
import os

logger = logging.getLogger(__name__)


class KnowledgeService:
    """Thin wrapper querying the Agent Bricks Knowledge Assistant endpoint."""

    def __init__(self):
        self.ka_endpoint = os.environ.get("KA_ENDPOINT_NAME", "")

    def _get_client(self):
        from backend.services import get_openai_client
        return get_openai_client()

    def retrieve_context_for_process(
        self, process_name: str, query: str | None = None
    ) -> str:
        prompt = query or f"What do we know about the {process_name} process? Include steps, owners, systems, and decision points."
        try:
            response = self._get_client().chat.completions.create(
                model=self.ka_endpoint,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1024,
                temperature=0.1,
            )
            return response.choices[0].message.content or "No prior documentation found."
        except Exception as e:
            logger.warning("KA query failed: %s", e)
            return "No prior documentation found."

    def answer_process_question(self, question: str, process_name: str | None = None) -> dict:
        prompt = question
        if process_name:
            prompt = f"Regarding the {process_name} process: {question}"
        try:
            response = self._get_client().chat.completions.create(
                model=self.ka_endpoint,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1024,
                temperature=0.2,
            )
            return {
                "answer": response.choices[0].message.content,
                "sources": [],
            }
        except Exception as e:
            logger.error("KA question failed: %s", e)
            return {"answer": f"Error querying knowledge base: {e}", "sources": []}

    def ingest_completed_interview(
        self, session_id: str, process_name: str, summary: str
    ) -> None:
        """Write interview summary to the UC Volume for KA auto-indexing."""
        try:
            from databricks.sdk import WorkspaceClient

            w = WorkspaceClient()
            catalog = os.environ.get("CATALOG", "process_intelligence")
            file_path = f"/Volumes/{catalog}/raw/documents/{process_name}_interview_{session_id}.txt"
            w.files.upload(file_path, summary.encode("utf-8"), overwrite=True)
            logger.info("Wrote interview summary to %s", file_path)
        except Exception as e:
            logger.error("Failed to write interview summary: %s", e)

    def get_ka_status(self) -> dict:
        if not self.ka_endpoint:
            return {"endpoint_name": "", "status": "NOT_CONFIGURED", "document_count": 0}
        try:
            import requests as _req
            from databricks.sdk import WorkspaceClient

            w = WorkspaceClient()
            auth = w.config.authenticate()
            host = w.config.host.rstrip("/")
            if host and not host.startswith("http"):
                host = f"https://{host}"

            # Get endpoint status via REST API (works in Apps service principal context)
            r = _req.get(
                f"{host}/api/2.0/serving-endpoints/{self.ka_endpoint}",
                headers=auth,
                timeout=10,
            )
            status = "UNKNOWN"
            if r.status_code == 200:
                state = r.json().get("state", {})
                status = state.get("ready", "UNKNOWN")

            # Count documents via Files API
            catalog = os.environ.get("CATALOG", "ausnet_process_intel_catalog")
            doc_count = 0
            try:
                r2 = _req.get(
                    f"{host}/api/2.0/fs/directories/Volumes/{catalog}/raw/documents",
                    headers=auth,
                    timeout=10,
                )
                if r2.status_code == 200:
                    doc_count = len(r2.json().get("contents", []))
            except Exception:
                pass

            return {
                "endpoint_name": self.ka_endpoint,
                "status": status,
                "document_count": doc_count,
            }
        except Exception as e:
            logger.error("Failed to get KA status: %s", e)
            return {
                "endpoint_name": self.ka_endpoint,
                "status": "UNKNOWN",
                "document_count": 0,
            }
