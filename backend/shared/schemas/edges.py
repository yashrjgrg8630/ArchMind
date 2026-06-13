"""Pydantic v2 models for all Neo4j edge types in the ArchMind knowledge graph.

Every edge carries mandatory metadata: confidence_score, source, last_seen.
confidence_score defaults to 0.0 — it is NEVER null.
"""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    """Return current UTC time."""
    return datetime.now(timezone.utc)


class EdgeMetadata(BaseModel):
    """Base metadata carried by every edge in the knowledge graph."""

    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    source: Literal["static_analysis", "runtime", "config"] = "static_analysis"
    last_seen: datetime = Field(default_factory=_utcnow)


class CallsEdge(EdgeMetadata):
    """(:Service)-[:CALLS]->(:Service)"""

    source_id: str
    target_id: str
    latency_p99: float | None = None
    error_rate: float | None = None


class DependsOnEdge(EdgeMetadata):
    """(:Service)-[:DEPENDS_ON]->(:ExternalDep)"""

    source_id: str
    target_id: str
    version: str | None = None
    is_dev_dep: bool = False


class UsesEdge(EdgeMetadata):
    """(:Service)-[:USES]->(:Database)"""

    source_id: str
    target_id: str
    access_type: str = "read_write"  # "read", "write", "read_write"


class PublishesToEdge(EdgeMetadata):
    """(:Service)-[:PUBLISHES_TO]->(:Queue)"""

    source_id: str
    target_id: str
    topic: str = ""


class SubscribesFromEdge(EdgeMetadata):
    """(:Service)-[:SUBSCRIBES_FROM]->(:Queue)"""

    source_id: str
    target_id: str
    topic: str = ""


class ExposesEdge(EdgeMetadata):
    """(:Service)-[:EXPOSES]->(:Endpoint)"""

    source_id: str
    target_id: str


class BelongsToEdge(EdgeMetadata):
    """(:Service)-[:BELONGS_TO]->(:BusinessDomain)"""

    source_id: str
    target_id: str


class DeploysEdge(EdgeMetadata):
    """(:DeploymentUnit)-[:DEPLOYS]->(:Service)"""

    source_id: str
    target_id: str


class DefinesEdge(EdgeMetadata):
    """(:File)-[:DEFINES]->(:Service)"""

    source_id: str
    target_id: str
