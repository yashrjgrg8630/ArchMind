"""Pydantic v2 models for all Neo4j node types in the ArchMind knowledge graph."""

from pydantic import BaseModel, Field


class ServiceNode(BaseModel):
    """Represents an application service (microservice, monolith, etc.)."""

    id: str
    name: str
    language: str | None = None
    framework: str | None = None
    version: str | None = None
    file_paths: list[str] = Field(default_factory=list)
    risk_score: float = Field(default=0.0, ge=0.0, le=1.0)
    debt_score: float = Field(default=0.0, ge=0.0, le=1.0)


class DatabaseNode(BaseModel):
    """Represents a database instance (SQL, NoSQL, in-memory)."""

    id: str
    name: str
    type: str  # "relational", "document", "key-value", "graph"
    host: str | None = None
    port: int | None = None
    schema_path: str | None = None


class QueueNode(BaseModel):
    """Represents a message queue or event stream."""

    id: str
    name: str
    type: str  # "kafka", "rabbitmq", "sqs", "redis-streams"
    topics: list[str] = Field(default_factory=list)


class InfraResourceNode(BaseModel):
    """Represents an infrastructure resource (cloud or local)."""

    id: str
    name: str
    provider: str  # "aws", "gcp", "azure", "local"
    resource_type: str  # e.g., "aws_instance", "google_storage_bucket"
    region: str | None = None


class ExternalDepNode(BaseModel):
    """Represents an external package dependency."""

    id: str
    name: str
    package_name: str
    version: str | None = None
    registry: str  # "pypi", "npm", "maven", "go-modules"


class EndpointNode(BaseModel):
    """Represents an API endpoint."""

    id: str
    path: str
    method: str  # "GET", "POST", "PUT", "DELETE", etc.
    service_id: str
    openapi_spec_path: str | None = None


class DeploymentUnitNode(BaseModel):
    """Represents a deployment artifact (container, lambda, etc.)."""

    id: str
    name: str
    type: str  # "docker", "kubernetes", "lambda", "ecs"
    config_path: str


class BusinessDomainNode(BaseModel):
    """Represents a bounded context / business domain."""

    id: str
    name: str
    description: str | None = None


class FileNode(BaseModel):
    """Represents a source file in the workspace."""

    id: str
    path: str
    language: str
    line_count: int = 0
    last_modified: str = ""  # ISO 8601


class GraphSnapshotNode(BaseModel):
    """Represents a point-in-time snapshot of the knowledge graph."""

    id: str
    timestamp: str  # ISO 8601
    workspace_path: str
    service_count: int = 0
    edge_count: int = 0
    trigger: str = "manual"  # "manual" | "file_watch"
