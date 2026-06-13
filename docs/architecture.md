# ArchMind — Architecture Documentation

## Overview

ArchMind is a VS Code extension with a local backend. The extension communicates with backend services over REST on localhost. All data stays local — no cloud dependency.

## System Components

### VS Code Extension (TypeScript)
- **Sidebar**: TreeDataProvider showing system overview and quick actions
- **Webview Dashboard**: React app with D3 force-directed graph and dependency table
- **Commands**: Registered in command palette for workspace analysis, dashboard, and graph management
- **Services**: BackendClient (REST), DockerManager (Docker Compose lifecycle), ConfigManager (settings), FileWatcher

### Backend Services (Docker Compose)

| Service | Framework | Port | Responsibility |
|---|---|---|---|
| Ingestion Agent | FastAPI | 8001 | Parse workspace → write graph to Neo4j |
| Graph Intelligence Agent | FastAPI | 8002 | Query Neo4j → detect patterns → compute metrics (Phase 2) |
| Simulation Agent | FastAPI | 8003 | Run what-if scenarios over graph topology (Phase 3) |
| Forecasting Agent | FastAPI | 8004 | Time-series analysis on historical snapshots (Phase 3) |
| Synthesis Agent | FastAPI | 8005 | Route questions → assemble evidence → generate LLM answers (Phase 2) |
| Neo4j | Neo4j 5 Community | 7687/7474 | Knowledge graph storage |
| ChromaDB | ChromaDB | 8000 | Vector embeddings for semantic search (Phase 2) |
| Ollama | Ollama | 11434 | Local LLM inference (Phase 2) |

### Agent Architecture (5 agents, strict single responsibility)

```
User Question
     │
     ▼
┌─────────────┐
│  Synthesis   │──── Routes to correct agent(s)
│   Agent      │
└──────┬──────┘
       │
  ┌────┼────┬─────────┐
  ▼    ▼    ▼         ▼
┌────┐┌────┐┌────┐┌──────┐
│Graph││Sim ││Fore││Ingest│
│Intel││    ││cast││ion   │
└──┬─┘└──┬─┘└──┬─┘└──┬───┘
   │     │     │     │
   └─────┴─────┴─────┘
            │
       ┌────┴────┐
       │  Neo4j  │
       └─────────┘
```

## Communication Patterns

- Extension → Backend: REST over localhost (axios / fetch with AbortController)
- Backend services → Neo4j: Bolt protocol (neo4j Python driver)
- Backend services → each other: REST (only Synthesis Agent calls other agents)
- No shared memory between services — all communication via defined REST contracts

## Data Flow

```
Workspace Files → Ingestion Agent → tree-sitter AST → ParseResult → Neo4j Graph
Neo4j Graph → Graph Intelligence Agent → Metrics JSON → Extension UI
Neo4j Graph → Simulation Agent → Blast Radius JSON → Extension UI
Neo4j Graph + Git Log → Forecasting Agent → Debt Trajectory → Extension UI
All of the above → Synthesis Agent + Ollama → Cited Answer → Extension UI
```

## Security Model

- No API keys in code
- All config via environment variables (.env for backend, VS Code settings for extension)
- No data leaves localhost
- Neo4j credentials configurable, default: neo4j/archmind-local
- Webview CSP: no inline scripts, no remote resources
