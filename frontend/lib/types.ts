export interface Case {
  id: string; title: string; case_number: string; description: string | null
  status: "open" | "active" | "closed" | "archived"; location: string | null
  occurred_at: string | null; created_at: string; updated_at: string
}

export interface Evidence {
  id: string; case_id: string; title: string; description: string | null
  type: string; source: string | null; status: string | null
  created_at: string; updated_at: string
}

export interface TimelineEvent {
  id: string; case_id: string; timestamp: string; description: string
  event_type: string; confidence: number | null; notes: string | null; created_at: string
}

export interface Witness {
  id: string; case_id: string; name: string; age: number | null; occupation: string | null
  relationship_to_case: string | null; credibility_score: number | null; notes: string | null
  created_at: string; updated_at: string
}

export interface Stats {
  total_cases: number; total_evidence: number; total_suspects: number; total_witnesses: number
  total_contradictions: number; total_timeline_events: number; total_agent_runs: number
  by_status: Record<string, number>
}

export interface AppSettings { llm_provider: string; llm_model: string }

export interface Contradiction {
  id: string; case_id: string; type: string; description: string
  item_a_summary: string | null; item_b_summary: string | null
  explanation: string; severity: "low" | "medium" | "high" | "critical"; resolved: boolean
}

export interface AgentLog {
  id: string; run_id: string; agent_name: string; duration_ms: number | null
  status: "pending" | "running" | "completed" | "failed"; error: string | null; created_at: string
  input: Record<string, unknown> | null; output: Record<string, unknown> | null
}

export interface ChatMessage { id: string; role: "user" | "assistant"; content: string }
export interface ChatCase { id: string; case_number: string; title: string }
export interface ChatSuspect { name: string; reason: string }
export interface ChatWitness { name: string; statement: string }
export interface ChatEvidence { title: string; description: string; type: string }
export interface ChatTimeline { timestamp: string; description: string }
export interface ChatContradiction { type: string; severity: string; detail: string }
export interface ChatSummary {
  case?: Record<string, string>; suspects: ChatSuspect[]; witnesses: ChatWitness[]
  evidence: ChatEvidence[]; timeline: ChatTimeline[]; contradictions: ChatContradiction[]
}
export interface ChatResponse { reply: string; summary: ChatSummary; case?: ChatCase | null }
