"""Pydantic v2 models for inter-service events and API request/response schemas."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    """Return current UTC time."""
    return datetime.now(timezone.utc)


class IngestionRequest(BaseModel):
    """Request body for POST /ingest endpoint."""

    workspace_path: str  # WSL2 path always (e.g., /mnt/d/MyWork/project)
    trigger: Literal["manual", "file_watch"] = "manual"
    include_git_metadata: bool = False


class IngestionResult(BaseModel):
    """Response body for POST /ingest endpoint."""

    snapshot_id: str
    timestamp: datetime = Field(default_factory=_utcnow)
    services_found: int = 0
    edges_found: int = 0
    files_parsed: int = 0
    errors: list[str] = Field(default_factory=list)


class GraphSummary(BaseModel):
    """Response body for GET /graph/summary endpoint."""

    total_nodes: int = 0
    total_edges: int = 0
    nodes_by_type: dict[str, int] = Field(default_factory=dict)
    edges_by_type: dict[str, int] = Field(default_factory=dict)
    last_snapshot_id: str | None = None
    last_snapshot_time: datetime | None = None


class HealthStatus(BaseModel):
    """Response body for GET /health endpoint."""

    status: str = "ok"
    neo4j_connected: bool = False
    node_count: int = 0
