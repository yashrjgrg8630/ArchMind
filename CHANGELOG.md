# Changelog

All notable changes to ArchMind will be documented in this file.

## [0.1.0] — Phase 1: Foundation — 2026-06-12

### Added
- **Docker Compose Infrastructure**: Neo4j 5 (Community), ChromaDB, Ollama — all local, zero cloud dependency
- **Ingestion Agent** (FastAPI on port 8001):
  - Python parser (tree-sitter): detects FastAPI/Flask/Django, imports, database connections
  - TypeScript parser (tree-sitter): detects Express/NestJS, imports, route definitions
  - Java parser (tree-sitter): detects Spring Boot, imports, endpoint annotations
  - Docker parser: docker-compose.yml services, depends_on, database images, Dockerfile
  - Manifest parser: package.json, requirements.txt, pyproject.toml, pom.xml, go.mod
  - Terraform parser: resource blocks → InfraResource nodes
  - OpenAPI parser: paths → Endpoint nodes
  - Graph writer with transaction safety, deduplication, schema validation
- **Knowledge Graph Schema** in Neo4j:
  - 9 node types: Service, Database, Queue, InfraResource, ExternalDep, Endpoint, DeploymentUnit, BusinessDomain, File
  - 9 edge types with mandatory confidence_score
  - GraphSnapshot versioning
- **VS Code Extension**:
  - Sidebar TreeDataProvider: system health, service count, dependency count, quick actions
  - Command palette: Analyze Workspace, Open Dashboard, Ask Architect (stub), Simulate Failure (stub), Show Service Graph, Reset Knowledge Graph
  - Docker lifecycle management: auto-start, status bar indicator
  - Backend REST client with 30s timeout, typed responses
  - Windows→WSL2 path conversion
- **Webview Dashboard** (React + Vite):
  - Architecture Graph: D3 force-directed graph with color-coded nodes, styled edges, drag/zoom/pan, click-to-select, details panel
  - Dependency Explorer: sortable/filterable table of all edges with confidence badges
  - VS Code theme-aware styling
