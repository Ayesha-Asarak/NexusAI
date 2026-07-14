# Architecture Diagrams

## Entity Relationship Diagram

```mermaid
erDiagram
    Organization ||--o{ User : has
    Organization ||--o{ Workflow : owns
    Organization ||--o{ KnowledgeBase : owns
    User ||--o{ Workflow : creates
    User ||--o{ Execution : runs
    User ||--o{ APIKey : has
    Workflow ||--o{ Execution : generates
    Execution ||--o{ ExecutionStep : contains
    KnowledgeBase ||--o{ Document : contains
    Document ||--o{ DocumentChunk : has
    Organization ||--o{ DailyAnalytics : tracks
    User ||--o{ AuditLog : generates
    Organization ||--o{ LLMUsageLog : consumes
```

## Multi-Agent Orchestration Sequence

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant O as Orchestrator
    participant P as Planner
    participant S as Supervisor
    participant A as Agent
    participant LLM as LLM Service

    U->>API: POST /agents/execute
    API->>O: execute_task(task)
    O->>P: Create plan
    P->>LLM: Generate plan
    LLM-->>P: Plan JSON
    P->>S: Route to next agent
    loop Until FINISH
        S->>LLM: Decide next agent
        LLM-->>S: Agent name
        S->>A: Execute agent
        A->>LLM: Complete task
        LLM-->>A: Result
        A->>S: Return result
    end
    S->>O: Final answer
    O-->>API: Result + trace
    API-->>U: AgentTaskResponse
```

## RAG Pipeline

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant C as Celery
    participant E as Extractor
    participant CH as Chunker
    participant EM as Embeddings
    participant Q as Qdrant

    U->>API: Upload document
    API->>C: process_document_task
    C->>E: Extract text
    E->>CH: Chunk text
    CH->>EM: Generate embeddings
    EM->>Q: Upsert vectors
    Q-->>C: Indexed

    U->>API: Query knowledge base
    API->>Q: Semantic search
    API->>API: BM25 keyword search
    API->>API: Cross-encoder rerank
    API->>LLM: Generate answer with context
    API-->>U: Answer + sources
```

## Workflow Execution

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant C as Celery
    participant W as WorkflowEngine
    participant A as Agent/LLM

    U->>API: POST /workflows/executions
    API->>C: execute_workflow_task
    C->>W: Execute workflow
    loop For each node
        W->>A: Execute node handler
        A-->>W: Node output
        W->>W: Update context
    end
    W-->>C: Execution complete
    C-->>API: Status update
    API-->>U: WebSocket notification
```
