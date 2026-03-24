import json
import logging
import os
import time
from datetime import datetime

from backend.models.schemas import ProcessMapResponse
from backend.services.delta_service import DeltaService
from backend.services.knowledge_service import KnowledgeService

logger = logging.getLogger(__name__)

_cache: dict[str, tuple[ProcessMapResponse, str, float]] = {}
CACHE_TTL = 60  # 1 minute


GRAPH_PROMPT = """Convert these process steps into a graph structure. Return ONLY valid JSON, no markdown fences, no explanation:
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
- Number nodes N1, N2, N3..."""


class ProcessMapService:
    def __init__(self, delta_service: DeltaService, knowledge_service: KnowledgeService):
        self.delta = delta_service
        self.knowledge = knowledge_service
        self.model = os.environ.get("SERVING_ENDPOINT_NAME", "claude-sonnet-4-5")

    def _get_client(self):
        from backend.services import get_openai_client
        return get_openai_client()

    async def generate_mermaid(self, process_name: str) -> ProcessMapResponse:
        if process_name in _cache:
            cached, _, cached_at = _cache[process_name]
            if time.time() - cached_at < CACHE_TTL:
                return cached

        steps = self.delta.get_steps_for_process_map(process_name)
        ka_context = self.knowledge.retrieve_context_for_process(
            process_name, query="process flow steps sequence"
        )

        if not steps and not ka_context.strip():
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail=f"No data found for process: {process_name}")

        input_data = {"steps": steps, "sop_context": ka_context}

        response = self._get_client().chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": GRAPH_PROMPT},
                {"role": "user", "content": json.dumps(input_data)},
            ],
            max_tokens=2048,
            temperature=0.1,
        )

        raw = response.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        graph = json.loads(raw)
        mermaid_str = self._graph_to_mermaid(graph)
        nodes = graph.get("nodes", [])
        edges = graph.get("edges", [])
        has_regulatory = any(n.get("regulatory") for n in nodes)

        result = ProcessMapResponse(
            process_name=process_name,
            mermaid=mermaid_str,
            node_count=len(nodes),
            edge_count=len(edges),
            has_regulatory_steps=has_regulatory,
            generated_at=datetime.utcnow().isoformat(),
        )
        _cache[process_name] = (result, raw, time.time())
        return result

    @staticmethod
    def _graph_to_mermaid(graph: dict) -> str:
        lines = [
            "flowchart TD",
            "    classDef step fill:#dbeafe,color:#1e3a5f,stroke:#3b82f6,stroke-width:1.5px,rx:6",
            "    classDef startend fill:#d1fae5,color:#064e3b,stroke:#10b981,stroke-width:2px",
            "    classDef decision fill:#fef3c7,color:#78350f,stroke:#f59e0b,stroke-width:2px",
            "    classDef exception fill:#fee2e2,color:#7f1d1d,stroke:#ef4444,stroke-width:1.5px",
            "    classDef regulatory fill:#ffedd5,color:#7c2d12,stroke:#f97316,stroke-width:2px",
        ]

        for node in graph.get("nodes", []):
            nid = node["id"]
            label = node.get("label", nid)
            ntype = node.get("type", "step")
            owner = node.get("owner")
            system = node.get("system")

            detail_parts = []
            if owner:
                detail_parts.append(f"Owner: {owner}")
            if system:
                detail_parts.append(f"System: {system}")
            raw_detail = "<br/>".join([label] + detail_parts) if detail_parts else label
            # Escape double quotes inside label so Mermaid quoted strings don't break
            detail = raw_detail.replace('"', "'")

            if ntype in ("start", "end"):
                # Stadium/pill shape — just the label, no owner/system clutter
                lines.append(f'    {nid}(["{label}"])')
                lines.append(f"    {nid}:::startend")
            elif ntype == "decision":
                lines.append(f'    {nid}{{"{detail}"}}')
                lines.append(f"    {nid}:::decision")
            elif ntype == "exception":
                lines.append(f'    {nid}[/"{detail}"/]')
                lines.append(f"    {nid}:::exception")
            else:
                lines.append(f'    {nid}["{detail}"]')
                if node.get("regulatory"):
                    lines.append(f"    {nid}:::regulatory")
                else:
                    lines.append(f"    {nid}:::step")

        for edge in graph.get("edges", []):
            src = edge["from"]
            dst = edge["to"]
            label = edge.get("label", "").replace('"', "'") if edge.get("label") else None
            if label:
                lines.append(f'    {src} -->|"{label}"| {dst}')
            else:
                lines.append(f"    {src} --> {dst}")

        return "\n".join(lines)
