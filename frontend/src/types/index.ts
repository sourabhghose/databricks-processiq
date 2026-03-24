export interface InterviewSession {
  session_id: string
  process_name: string
  sme_email: string
  status: "in_progress" | "complete"
  created_at: string
  step_count: number
}

export interface ProcessStep {
  process_name: string
  step_number: number
  step_description: string
  step_owner: string | null
  step_type: string | null
  system_used: string | null
  is_decision_point: boolean
  decision_condition: string | null
  exception_path: string | null
  handoff_to: string | null
  regulatory_checkpoint: boolean
  confidence: "high" | "medium" | "low"
  needs_followup: boolean
  source_sme_email: string
}

export interface GapRecord {
  process_name: string
  step_number: number
  step_description: string
  source_sme_email: string
  session_id: string
  gap_reason: string
}

export interface CoverageData {
  process_name: string
  dimension: string
  coverage: number
}

export interface FollowUpRecord {
  followup_id: string
  process_name: string
  sme_email: string
  gap_reason: string
  followup_url: string
  status: string
}

export interface KnowledgeAnswer {
  answer: string
  sources: string[]
  process_name: string | null
}

export interface AgentBricksStatus {
  ka_endpoint_name: string
  ka_status: "ONLINE" | "PROVISIONING" | "OFFLINE"
  ka_document_count: number
  ie_endpoint_name: string
  ie_status: "ONLINE" | "PROVISIONING" | "OFFLINE"
  genie_space_id: string
  genie_status: string
  mas_endpoint_name: string
  mas_status: string
  mas_agents_count: number
}

export interface ProcessMapResponse {
  process_name: string
  mermaid: string
  node_count: number
  edge_count: number
  has_regulatory_steps: boolean
  generated_at: string
}

export interface Message {
  role: "user" | "assistant"
  content: string
  timestamp: string
}

export interface RiskScore {
  process_name: string
  total_steps: number
  sme_count: number
  session_count: number
  low_confidence_steps: number
  medium_confidence_steps: number
  missing_owners: number
  missing_systems: number
  decision_count: number
  exception_count: number
  handoff_count: number
  regulatory_count: number
  followup_count: number
  risk_score: number
}

export interface SmeCoverage {
  source_sme_email: string
  process_name: string
  steps_contributed: number
  session_count: number
  high_confidence_steps: number
  pct_high_confidence: number
}

export interface EnrichedGap extends GapRecord {
  confidence: 'high' | 'medium' | 'low'
  priority_score: number
}
