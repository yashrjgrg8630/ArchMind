# ADR 001: Neo4j Over PostgreSQL for Knowledge Graph

## Status
Accepted

## Context
ArchMind needs to store a knowledge graph of software architecture: services, dependencies, databases, and their relationships. Key queries include multi-hop traversal (e.g., "what breaks if service X fails?" requires BFS through CALLS edges), cycle detection, and shortest path analysis.

## Decision
Use **Neo4j 5.x Community Edition** as the primary data store.

## Rationale

### Why Neo4j
- **Multi-hop traversal**: Cypher's `MATCH path = (a)-[:CALLS*]->(b)` handles arbitrary-depth graph traversal in one query. PostgreSQL requires recursive CTEs that become unmaintainable past 3–4 levels.
- **Native graph algorithms**: PageRank, BFS, shortest path, community detection via APOC/GDS libraries.
- **Schema flexibility**: Property graph model naturally represents the heterogeneous node types (Service, Database, Queue, etc.) without complex table joins.
- **Performance**: Adjacency-free index means relationship traversal is O(1) per hop regardless of graph size.

### Why NOT PostgreSQL
- Multi-hop dependency queries require deeply nested subqueries or recursive CTEs.
- 5-level-deep `SELECT * FROM deps WHERE service_id IN (SELECT ...)` is unmaintainable.
- No native graph algorithms — would require application-level implementation.
- Junction tables for many-to-many relationships add complexity without benefit for graph-shaped data.

## Consequences
- Team must learn Cypher query language.
- Docker Compose adds Neo4j container (additional ~500MB image).
- Graph schema must be documented and maintained (see graph-schema.md).
- All Cypher queries centralized in `cypher_queries.py` for maintainability.
