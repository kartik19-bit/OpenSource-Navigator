export interface SourceItem {
  label?: string;
  title?: string;
  source_type?: string;
  url?: string;
  document_id?: string;
  chunk_id?: string;
  content?: string;
  score?: number;
}

export interface ContextStats {
  retrieved_chunks: number;
  used_chunks: number;
  estimated_context_tokens: number;
}

export interface GuardrailStatus {
  passed: boolean;
  stage?: string | null;
  reason?: string | null;
  evidence_confidence?: number | null;
  citation_valid?: boolean | null;
}

export interface CitationValidation {
  is_valid: boolean;
  cited_labels: string[];
  invalid_labels: string[];
  warning?: string | null;
}

export interface QueryResponse {
  query: string;
  answer: string;
  sources: SourceItem[];
  citation_validation?: CitationValidation | null;
  context_stats?: ContextStats | null;
  guardrail_status?: GuardrailStatus | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  responseMeta?: {
    sources: SourceItem[];
    context_stats?: ContextStats | null;
    guardrail_status?: GuardrailStatus | null;
    latencySeconds?: number;
  };
}

