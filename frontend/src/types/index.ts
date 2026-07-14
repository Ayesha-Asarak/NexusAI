export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  avatar_url: string | null;
  organization_id: string | null;
  created_at: string;
  last_login: string | null;
}

export interface Workflow {
  id: string;
  name: string;
  description: string | null;
  status: string;
  definition: WorkflowDefinition;
  version: number;
  tags: string[] | null;
  trigger_type: string;
  organization_id: string;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface WorkflowDefinition {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  viewport?: { x: number; y: number; zoom: number };
}

export interface WorkflowNode {
  id: string;
  type: string;
  position: { x: number; y: number };
  data: Record<string, unknown>;
}

export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
  sourceHandle?: string;
  targetHandle?: string;
  label?: string;
}

export interface Execution {
  id: string;
  workflow_id: string;
  user_id: string;
  status: string;
  input_data: Record<string, unknown> | null;
  output_data: Record<string, unknown> | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  tokens_used: number;
  cost_usd: number | null;
  current_node: string | null;
  created_at: string;
}

export interface KnowledgeBase {
  id: string;
  name: string;
  description: string | null;
  collection_name: string;
  document_count: number;
  chunk_count: number;
  tags: string[] | null;
  organization_id: string;
  created_at: string;
}

export interface Document {
  id: string;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  status: string;
  chunk_count: number;
  tags: string[] | null;
  created_at: string;
}

export interface AgentConfig {
  id: string;
  name: string;
  agent_type: string;
  description: string | null;
  llm_provider: string;
  llm_model: string;
  temperature: number;
  is_active: boolean;
  is_public: boolean;
  created_at: string;
}

export interface AnalyticsOverview {
  total_executions: number;
  success_rate: number;
  total_tokens: number;
  total_cost_usd: number;
  avg_latency_ms: number;
  active_workflows: number;
  documents_indexed: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface AgentTaskResponse {
  result: string;
  agents_used: string[];
  trace: Record<string, unknown>[];
  tokens_used: number;
  cost_usd: number;
}

export interface RAGQueryResponse {
  answer: string;
  sources: Array<{
    filename: string;
    document_id: string;
    chunk_index: number;
    score: number;
    excerpt: string;
  }>;
  tokens_used: number;
}
