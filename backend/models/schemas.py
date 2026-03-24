from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class StartInterviewRequest(BaseModel):
    process_name: str
    sme_name: str
    sme_email: str
    sme_role: str
    followup_mode: bool = False
    followup_context: str = ""
    prior_session_id: str = ""


class SendMessageRequest(BaseModel):
    session_id: str
    message: str
    process_name: str
    sme_email: str


class KnowledgeQueryRequest(BaseModel):
    question: str
    process_name: Optional[str] = None


class IngestDocumentRequest(BaseModel):
    file_path: str
    process_name: str
    doc_type: str


class InterviewSession(BaseModel):
    session_id: str
    process_name: str
    sme_email: str
    status: str
    created_at: datetime
    step_count: int


class ProcessStep(BaseModel):
    process_name: str
    step_number: int
    step_description: str
    step_owner: Optional[str] = None
    step_type: Optional[str] = None
    system_used: Optional[str] = None
    is_decision_point: bool
    decision_condition: Optional[str] = None
    exception_path: Optional[str] = None
    handoff_to: Optional[str] = None
    regulatory_checkpoint: bool
    confidence: str
    needs_followup: bool
    source_sme_email: str


class GapRecord(BaseModel):
    process_name: str
    step_number: int
    step_description: str
    source_sme_email: str
    session_id: str
    gap_reason: str


class CoverageData(BaseModel):
    process_name: str
    dimension: str
    coverage: float


class FollowUpRecord(BaseModel):
    followup_id: str
    process_name: str
    sme_email: str
    gap_reason: str
    followup_url: str
    status: str


class KnowledgeAnswer(BaseModel):
    answer: str
    sources: list[str]
    process_name: Optional[str] = None


class AgentBricksStatus(BaseModel):
    ka_endpoint_name: str
    ka_status: str
    ka_document_count: int
    ie_endpoint_name: str
    ie_status: str
    genie_space_id: str
    genie_status: str
    mas_endpoint_name: str
    mas_status: str
    mas_agents_count: int


class ProcessMapResponse(BaseModel):
    process_name: str
    mermaid: str
    node_count: int
    edge_count: int
    has_regulatory_steps: bool
    generated_at: str
