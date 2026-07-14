"""Pydantic request/response schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from models.user import UserRole


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1, max_length=255)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: str | None = None
    avatar_url: str | None = None
    preferences: dict | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    avatar_url: str | None
    organization_id: UUID | None
    created_at: datetime
    last_login: datetime | None


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")
    description: str | None = None


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    description: str | None
    plan: str
    tokens_used: int
    token_limit: int
    created_at: datetime


class WorkflowNode(BaseModel):
    id: str
    type: str
    position: dict
    data: dict


class WorkflowEdge(BaseModel):
    id: str
    source: str
    target: str
    source_handle: str | None = None
    target_handle: str | None = None
    label: str | None = None


class WorkflowDefinition(BaseModel):
    nodes: list[WorkflowNode]
    edges: list[WorkflowEdge]
    viewport: dict | None = None


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    definition: WorkflowDefinition
    trigger_type: str = "manual"
    trigger_config: dict | None = None
    tags: list[str] | None = None


class WorkflowUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    definition: WorkflowDefinition | None = None
    status: str | None = None
    trigger_type: str | None = None
    trigger_config: dict | None = None
    tags: list[str] | None = None


class WorkflowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    status: str
    definition: dict
    version: int
    tags: list | None
    trigger_type: str
    organization_id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime


class ExecutionCreate(BaseModel):
    workflow_id: UUID
    input_data: dict | None = None


class ExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workflow_id: UUID
    user_id: UUID
    status: str
    input_data: dict | None
    output_data: dict | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    duration_ms: int | None
    tokens_used: int
    cost_usd: float | None
    current_node: str | None
    created_at: datetime


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] | None = None
    settings: dict | None = None


class KnowledgeBaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    collection_name: str
    document_count: int
    chunk_count: int
    tags: list | None
    organization_id: UUID
    created_at: datetime


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    chunk_count: int
    tags: list | None
    created_at: datetime


class AgentConfigCreate(BaseModel):
    name: str
    agent_type: str
    description: str | None = None
    system_prompt: str | None = None
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 4096
    tools: list[str] | None = None
    config: dict | None = None


class AgentConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    agent_type: str
    description: str | None
    llm_provider: str
    llm_model: str
    temperature: float
    is_active: bool
    is_public: bool
    created_at: datetime


class RAGQueryRequest(BaseModel):
    query: str
    knowledge_base_id: UUID
    top_k: int = 5
    use_reranking: bool = True


class RAGQueryResponse(BaseModel):
    answer: str
    sources: list[dict]
    tokens_used: int


class AgentTaskRequest(BaseModel):
    task: str
    context: dict | None = None
    agent_types: list[str] | None = None
    knowledge_base_ids: list[UUID] | None = None


class AgentTaskResponse(BaseModel):
    result: str
    agents_used: list[str]
    trace: list[dict]
    tokens_used: int
    cost_usd: float


class AnalyticsOverview(BaseModel):
    total_executions: int
    success_rate: float
    total_tokens: int
    total_cost_usd: float
    avg_latency_ms: float
    active_workflows: int
    documents_indexed: int


class DailyMetric(BaseModel):
    date: str
    executions: int
    tokens: int
    cost: float


class APIKeyCreate(BaseModel):
    name: str
    scopes: list[str] | None = None


class APIKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    key_prefix: str
    is_active: bool
    scopes: list | None
    created_at: datetime
    last_used: datetime | None


class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
    pages: int


class HealthResponse(BaseModel):
    status: str
    version: str
    services: dict[str, str]
