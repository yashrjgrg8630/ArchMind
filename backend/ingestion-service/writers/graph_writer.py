"""Graph writer — takes ParseResult objects and writes them to Neo4j.

Responsibilities:
- Deduplicates nodes by ID before writing
- Validates no orphan edges (both source and target nodes must exist)
- All writes in a single Neo4j transaction — full rollback on failure
- Creates GraphSnapshot node atomically after successful write
- Uses MERGE (not CREATE) for idempotent re-ingestion
- Sets confidence_score to 0.0 if missing — never null
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from parsers.base_parser import ParseResult

logger = logging.getLogger("archmind.writer")

# ──────────────────────────────────────────────
# Centralized Cypher Queries
# All Cypher queries in one place — no inline query strings elsewhere
# ──────────────────────────────────────────────

CYPHER_MERGE_NODE = {
    "Service": """
        MERGE (n:Service {id: $id})
        SET n.name = $name,
            n.language = $language,
            n.framework = $framework,
            n.version = $version,
            n.file_paths = $file_paths,
            n.risk_score = $risk_score,
            n.debt_score = $debt_score
    """,
    "Database": """
        MERGE (n:Database {id: $id})
        SET n.name = $name,
            n.type = $type,
            n.host = $host,
            n.port = $port,
            n.schema_path = $schema_path
    """,
    "Queue": """
        MERGE (n:Queue {id: $id})
        SET n.name = $name,
            n.type = $type,
            n.topics = $topics
    """,
    "InfraResource": """
        MERGE (n:InfraResource {id: $id})
        SET n.name = $name,
            n.provider = $provider,
            n.resource_type = $resource_type,
            n.region = $region
    """,
    "ExternalDep": """
        MERGE (n:ExternalDep {id: $id})
        SET n.name = $name,
            n.package_name = $package_name,
            n.version = $version,
            n.registry = $registry
    """,
    "Endpoint": """
        MERGE (n:Endpoint {id: $id})
        SET n.path = $path,
            n.method = $method,
            n.service_id = $service_id,
            n.openapi_spec_path = $openapi_spec_path
    """,
    "DeploymentUnit": """
        MERGE (n:DeploymentUnit {id: $id})
        SET n.name = $name,
            n.type = $type,
            n.config_path = $config_path
    """,
    "BusinessDomain": """
        MERGE (n:BusinessDomain {id: $id})
        SET n.name = $name,
            n.description = $description
    """,
    "File": """
        MERGE (n:File {id: $id})
        SET n.path = $path,
            n.language = $language,
            n.line_count = $line_count,
            n.last_modified = $last_modified
    """,
}

CYPHER_MERGE_EDGE = {
    "CALLS": """
        MATCH (s:Service {id: $source_id})
        MATCH (t:Service {id: $target_id})
        MERGE (s)-[r:CALLS]->(t)
        SET r.latency_p99 = $latency_p99,
            r.error_rate = $error_rate,
            r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
    "DEPENDS_ON": """
        MATCH (s:Service {id: $source_id})
        MATCH (t:ExternalDep {id: $target_id})
        MERGE (s)-[r:DEPENDS_ON]->(t)
        SET r.version = $version,
            r.is_dev_dep = $is_dev_dep,
            r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
    "USES": """
        MATCH (s:Service {id: $source_id})
        MATCH (t:Database {id: $target_id})
        MERGE (s)-[r:USES]->(t)
        SET r.access_type = $access_type,
            r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
    "PUBLISHES_TO": """
        MATCH (s:Service {id: $source_id})
        MATCH (t:Queue {id: $target_id})
        MERGE (s)-[r:PUBLISHES_TO]->(t)
        SET r.topic = $topic,
            r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
    "SUBSCRIBES_FROM": """
        MATCH (s:Service {id: $source_id})
        MATCH (t:Queue {id: $target_id})
        MERGE (s)-[r:SUBSCRIBES_FROM]->(t)
        SET r.topic = $topic,
            r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
    "EXPOSES": """
        MATCH (s:Service {id: $source_id})
        MATCH (t:Endpoint {id: $target_id})
        MERGE (s)-[r:EXPOSES]->(t)
        SET r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
    "BELONGS_TO": """
        MATCH (s:Service {id: $source_id})
        MATCH (t:BusinessDomain {id: $target_id})
        MERGE (s)-[r:BELONGS_TO]->(t)
        SET r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
    "DEPLOYS": """
        MATCH (s:DeploymentUnit {id: $source_id})
        MATCH (t:Service {id: $target_id})
        MERGE (s)-[r:DEPLOYS]->(t)
        SET r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
    "DEFINES": """
        MATCH (s:File {id: $source_id})
        MATCH (t:Service {id: $target_id})
        MERGE (s)-[r:DEFINES]->(t)
        SET r.confidence_score = $confidence_score,
            r.source = $source,
            r.last_seen = $last_seen
    """,
}

CYPHER_CREATE_SNAPSHOT = """
    CREATE (s:GraphSnapshot {
        id: $id,
        timestamp: $timestamp,
        workspace_path: $workspace_path,
        service_count: $service_count,
        edge_count: $edge_count,
        trigger: $trigger
    })
"""

CYPHER_COUNT_NODES = "MATCH (n) RETURN count(n) AS cnt"
CYPHER_COUNT_EDGES = "MATCH ()-[r]->() RETURN count(r) AS cnt"
CYPHER_CLEAR_ALL = "MATCH (n) DETACH DELETE n"

CYPHER_NODES_BY_TYPE = """
    MATCH (n)
    WHERE labels(n)[0] = $label
    RETURN n
"""

CYPHER_ALL_NODES = """
    MATCH (n)
    WHERE NOT n:GraphSnapshot
    RETURN n, labels(n)[0] AS label
"""

CYPHER_ALL_EDGES = """
    MATCH (s)-[r]->(t)
    RETURN s.id AS source_id, t.id AS target_id,
           type(r) AS type, properties(r) AS props,
           labels(s)[0] AS source_label, labels(t)[0] AS target_label
"""

CYPHER_GRAPH_SUMMARY = """
    MATCH (n)
    WHERE NOT n:GraphSnapshot
    WITH labels(n)[0] AS label, count(n) AS cnt
    RETURN label, cnt
"""

CYPHER_EDGE_SUMMARY = """
    MATCH ()-[r]->()
    WITH type(r) AS rel_type, count(r) AS cnt
    RETURN rel_type, cnt
"""

CYPHER_LAST_SNAPSHOT = """
    MATCH (s:GraphSnapshot)
    RETURN s
    ORDER BY s.timestamp DESC
    LIMIT 1
"""


class GraphWriter:
    """Writes parsed results to Neo4j with transactional safety."""

    def __init__(self, neo4j_client: Any) -> None:
        self._client = neo4j_client

    async def write(
        self,
        results: list[ParseResult],
        workspace_path: str,
        trigger: str = "manual",
    ) -> dict[str, Any]:
        """Write all parse results to Neo4j in a single transaction.

        Args:
            results: List of ParseResult objects from parsers.
            workspace_path: The workspace path that was ingested.
            trigger: "manual" or "file_watch".

        Returns:
            Dict with snapshot_id, service_count, edge_count, etc.
        """
        # Collect and deduplicate nodes
        nodes_by_id: dict[str, dict] = {}
        all_edges: list[dict] = []
        errors: list[str] = []

        for r in results:
            errors.extend(r.errors)
            for node in r.nodes:
                node_id = node.get("id", "")
                if node_id:
                    # Keep latest version of each node (last write wins)
                    if node_id in nodes_by_id:
                        # Merge file_paths for Service nodes
                        existing = nodes_by_id[node_id]
                        if (
                            existing.get("label") == "Service"
                            and node.get("label") == "Service"
                        ):
                            existing_paths = existing.get("file_paths", [])
                            new_paths = node.get("file_paths", [])
                            merged_paths = list(
                                set(existing_paths + new_paths)
                            )
                            node["file_paths"] = merged_paths
                            # Keep framework if the new one has it
                            if not node.get("framework"):
                                node["framework"] = existing.get("framework")
                    nodes_by_id[node_id] = node

            for edge in r.edges:
                # Ensure confidence_score is never null
                if edge.get("confidence_score") is None:
                    edge["confidence_score"] = 0.0
                # Ensure last_seen is set
                if not edge.get("last_seen"):
                    edge["last_seen"] = datetime.now(timezone.utc).isoformat()
                # Ensure source is set
                if not edge.get("source"):
                    edge["source"] = "static_analysis"
                all_edges.append(edge)

        # Validate edges — both source and target must exist
        node_ids = set(nodes_by_id.keys())
        valid_edges: list[dict] = []
        for edge in all_edges:
            src = edge.get("source_id", "")
            tgt = edge.get("target_id", "")
            if src in node_ids and tgt in node_ids:
                valid_edges.append(edge)
            else:
                logger.warning(
                    "Skipping orphan edge %s: %s → %s (missing node)",
                    edge.get("type"),
                    src[:8],
                    tgt[:8],
                )

        # Build transaction queries
        queries: list[tuple[str, dict[str, Any] | None]] = []

        # Write nodes
        for node in nodes_by_id.values():
            label = node.get("label", "")
            cypher = CYPHER_MERGE_NODE.get(label)
            if cypher:
                params = {k: v for k, v in node.items() if k != "label"}
                queries.append((cypher, params))
            else:
                logger.warning("Unknown node label: %s", label)

        # Write edges
        for edge in valid_edges:
            edge_type = edge.get("type", "")
            cypher = CYPHER_MERGE_EDGE.get(edge_type)
            if cypher:
                params = {
                    k: v
                    for k, v in edge.items()
                    if k not in ("type", "source_label", "target_label")
                }
                # Convert datetime to string if needed
                if hasattr(params.get("last_seen"), "isoformat"):
                    params["last_seen"] = params["last_seen"].isoformat()
                queries.append((cypher, params))
            else:
                logger.warning("Unknown edge type: %s", edge_type)

        # Count services
        service_count = sum(
            1 for n in nodes_by_id.values() if n.get("label") == "Service"
        )

        # Create snapshot
        snapshot_id = str(uuid.uuid4())[:8]
        now = datetime.now(timezone.utc).isoformat()
        queries.append(
            (
                CYPHER_CREATE_SNAPSHOT,
                {
                    "id": snapshot_id,
                    "timestamp": now,
                    "workspace_path": workspace_path,
                    "service_count": service_count,
                    "edge_count": len(valid_edges),
                    "trigger": trigger,
                },
            )
        )

        # Execute all queries in a single transaction
        if queries:
            await self._client.execute_write_transaction(queries)
            logger.info(
                "Wrote %d nodes + %d edges to Neo4j (snapshot: %s)",
                len(nodes_by_id),
                len(valid_edges),
                snapshot_id,
            )

        return {
            "snapshot_id": snapshot_id,
            "timestamp": now,
            "services_found": service_count,
            "edges_found": len(valid_edges),
            "files_parsed": sum(
                1 for n in nodes_by_id.values() if n.get("label") == "File"
            ),
            "nodes_written": len(nodes_by_id),
            "errors": errors,
        }

    async def get_summary(self) -> dict[str, Any]:
        """Get a summary of the current graph state."""
        # Nodes by type
        node_results = await self._client.execute_read(CYPHER_GRAPH_SUMMARY)
        nodes_by_type = {r["label"]: r["cnt"] for r in node_results}
        total_nodes = sum(nodes_by_type.values())

        # Edges by type
        edge_results = await self._client.execute_read(CYPHER_EDGE_SUMMARY)
        edges_by_type = {r["rel_type"]: r["cnt"] for r in edge_results}
        total_edges = sum(edges_by_type.values())

        # Last snapshot
        snapshot_results = await self._client.execute_read(CYPHER_LAST_SNAPSHOT)
        last_snapshot_id = None
        last_snapshot_time = None
        if snapshot_results:
            snap = snapshot_results[0].get("s", {})
            last_snapshot_id = snap.get("id")
            last_snapshot_time = snap.get("timestamp")

        return {
            "total_nodes": total_nodes,
            "total_edges": total_edges,
            "nodes_by_type": nodes_by_type,
            "edges_by_type": edges_by_type,
            "last_snapshot_id": last_snapshot_id,
            "last_snapshot_time": last_snapshot_time,
        }

    async def get_all_nodes(self, node_type: str | None = None) -> list[dict]:
        """Fetch all nodes, optionally filtered by type."""
        if node_type:
            results = await self._client.execute_read(
                CYPHER_NODES_BY_TYPE, {"label": node_type}
            )
            return [dict(r["n"]) for r in results]
        else:
            results = await self._client.execute_read(CYPHER_ALL_NODES)
            nodes = []
            for r in results:
                node = dict(r["n"])
                node["label"] = r["label"]
                nodes.append(node)
            return nodes

    async def get_all_edges(self, source_id: str | None = None) -> list[dict]:
        """Fetch all edges, optionally filtered by source."""
        if source_id:
            query = """
                MATCH (s {id: $source_id})-[r]->(t)
                RETURN s.id AS source_id, t.id AS target_id,
                       type(r) AS type, properties(r) AS props,
                       labels(s)[0] AS source_label, labels(t)[0] AS target_label
            """
            results = await self._client.execute_read(query, {"source_id": source_id})
        else:
            results = await self._client.execute_read(CYPHER_ALL_EDGES)

        edges = []
        for r in results:
            edge = {
                "source_id": r["source_id"],
                "target_id": r["target_id"],
                "type": r["type"],
                "source_label": r["source_label"],
                "target_label": r["target_label"],
            }
            edge.update(r.get("props", {}))
            edges.append(edge)
        return edges

    async def get_full_graph(self) -> dict[str, list]:
        """Get the complete graph for D3 visualization."""
        nodes = await self.get_all_nodes()
        edges = await self.get_all_edges()
        return {"nodes": nodes, "edges": edges}

    async def clear_graph(self) -> dict[str, Any]:
        """Delete all nodes and edges from the graph."""
        count_result = await self._client.execute_read(CYPHER_COUNT_NODES)
        node_count = count_result[0]["cnt"] if count_result else 0

        await self._client.execute_write(CYPHER_CLEAR_ALL)
        logger.info("Cleared %d nodes from graph", node_count)

        return {"deleted": True, "nodes_removed": node_count}
