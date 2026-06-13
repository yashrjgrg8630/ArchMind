# ArchMind — Knowledge Graph Schema

## Node Types

### Service
Represents an application service (microservice, monolith, etc.)
```cypher
(:Service {
    id: string,           -- UUID
    name: string,         -- Human-readable service name
    language: string,     -- "python", "typescript", "java", "go", etc.
    framework: string,    -- "fastapi", "express", "spring-boot", etc.
    version: string,      -- Detected version if available
    file_paths: [string], -- Files belonging to this service
    risk_score: float,    -- 0.0–1.0, computed by Graph Intelligence Agent
    debt_score: float     -- 0.0–1.0, computed by Forecasting Agent
})
```

### Database
Represents a database instance (SQL, NoSQL, in-memory)
```cypher
(:Database {
    id: string,
    name: string,         -- "postgres", "redis", "mongodb", etc.
    type: string,         -- "relational", "document", "key-value", "graph"
    host: string,         -- Hostname if detected
    port: int,            -- Port if detected
    schema_path: string   -- Path to schema file if exists
})
```

### Queue
Represents a message queue or event stream
```cypher
(:Queue {
    id: string,
    name: string,         -- "kafka", "rabbitmq", "sqs", etc.
    type: string,         -- "kafka", "rabbitmq", "sqs", "redis-streams"
    topics: [string]      -- Topic/queue names if detected
})
```

### InfraResource
Represents an infrastructure resource (cloud or local)
```cypher
(:InfraResource {
    id: string,
    name: string,
    provider: string,     -- "aws", "gcp", "azure", "local"
    resource_type: string,-- "aws_instance", "google_storage_bucket", etc.
    region: string        -- Region if specified
})
```

### ExternalDep
Represents an external package dependency
```cypher
(:ExternalDep {
    id: string,
    name: string,         -- Display name
    package_name: string, -- Exact package name (e.g., "fastapi", "@types/react")
    version: string,      -- Version constraint (e.g., ">=0.110.0", "^18.0.0")
    registry: string      -- "pypi", "npm", "maven", "go-modules"
})
```

### Endpoint
Represents an API endpoint
```cypher
(:Endpoint {
    id: string,
    path: string,         -- "/api/v1/users"
    method: string,       -- "GET", "POST", "PUT", "DELETE"
    service_id: string,   -- Foreign key to parent Service
    openapi_spec_path: string -- Path to OpenAPI spec file if exists
})
```

### DeploymentUnit
Represents a deployment artifact (container, lambda, etc.)
```cypher
(:DeploymentUnit {
    id: string,
    name: string,
    type: string,         -- "docker", "kubernetes", "lambda", "ecs"
    config_path: string   -- Path to Dockerfile, k8s manifest, etc.
})
```

### BusinessDomain
Represents a bounded context / business domain
```cypher
(:BusinessDomain {
    id: string,
    name: string,
    description: string
})
```

### File
Represents a source file in the workspace
```cypher
(:File {
    id: string,
    path: string,         -- Relative path from workspace root
    language: string,     -- "python", "typescript", "java", etc.
    line_count: int,
    last_modified: string -- ISO 8601 timestamp
})
```

### GraphSnapshot
Represents a point-in-time snapshot of the knowledge graph
```cypher
(:GraphSnapshot {
    id: string,
    timestamp: string,    -- ISO 8601
    workspace_path: string,
    service_count: int,
    edge_count: int,
    trigger: string       -- "manual" | "file_watch"
})
```

## Edge Types

All edges carry mandatory metadata:
```
confidence_score: float  -- 0.0–1.0, NEVER null
source: string           -- "static_analysis" | "runtime" | "config"
last_seen: string        -- ISO 8601 timestamp
```

| Edge | From | To | Additional Properties |
|---|---|---|---|
| CALLS | Service | Service | latency_p99, error_rate |
| DEPENDS_ON | Service | ExternalDep | version, is_dev_dep |
| USES | Service | Database | access_type |
| PUBLISHES_TO | Service | Queue | topic |
| SUBSCRIBES_FROM | Service | Queue | topic |
| EXPOSES | Service | Endpoint | — |
| BELONGS_TO | Service | BusinessDomain | — |
| DEPLOYS | DeploymentUnit | Service | — |
| DEFINES | File | Service | — |

## Constraints

1. `confidence_score` is mandatory on every edge — default 0.0 if unknown, NEVER null
2. Every ingestion run creates exactly one `GraphSnapshot` node
3. Nodes use MERGE (not CREATE) — idempotent on re-ingestion
4. No orphan edges — both source and target nodes must exist
5. All writes in a single transaction — full rollback on failure
