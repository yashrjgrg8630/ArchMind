# ArchMind — AI Architecture Intelligence Platform

> An AI software architect embedded directly inside VS Code. Reads your codebase, builds a live knowledge graph, and answers architectural questions — with cited, traceable evidence from your actual code.

## What ArchMind Is

ArchMind is a VS Code extension that:
- **Ingests** your workspace (source code, configs, Dockerfiles, CI/CD YAML, IaC, OpenAPI specs, dependency manifests)
- **Builds** a persistent knowledge graph in Neo4j representing your software architecture
- **Visualizes** the architecture as an interactive force-directed graph
- **Reasons** about architectural patterns, bottlenecks, and failure points

## What ArchMind Is NOT

- ❌ Not a code generator (that's Copilot)
- ❌ Not a linter (that's ESLint)
- ❌ Not a runtime monitor (that's Datadog)
- ❌ Not a service catalog (that's Backstage)

## Quick Start

```bash
# 1. Clone the repo
git clone <repo-url> && cd archmind

# 2. Start backend services
cd backend && docker compose up -d

# 3. Install extension dependencies
cd ../extension && npm install

# 4. Build webview UI
cd webview-ui && npm install && npm run build

# 5. Press F5 in VS Code to launch Extension Development Host
```

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  VS Code Extension               │
│  ┌──────────┐  ┌──────────┐  ┌───────────────┐  │
│  │ Sidebar  │  │ Commands │  │   Webview      │  │
│  │ (Tree)   │  │ (Palette)│  │  (React+D3)   │  │
│  └────┬─────┘  └────┬─────┘  └───────┬───────┘  │
│       └──────────────┼────────────────┘           │
│                      │ REST (localhost)            │
└──────────────────────┼────────────────────────────┘
                       │
┌──────────────────────┼────────────────────────────┐
│              Docker Compose (local)                │
│  ┌───────────────┐  ┌─────────┐  ┌────────────┐  │
│  │  Ingestion    │  │  Neo4j  │  │  ChromaDB   │  │
│  │  Agent :8001  │──│  :7687  │  │  :8000      │  │
│  └───────────────┘  └─────────┘  └────────────┘  │
│                                   ┌────────────┐  │
│                                   │  Ollama     │  │
│                                   │  :11434     │  │
│                                   └────────────┘  │
└───────────────────────────────────────────────────┘
```

## Phase 1 Features (Current)

- [x] Docker Compose infrastructure (Neo4j, ChromaDB, Ollama)
- [x] Ingestion Agent with parsers for Python, TypeScript, Java, Docker, manifests, Terraform, OpenAPI
- [x] Knowledge graph stored in Neo4j with full schema validation
- [x] VS Code sidebar with system health overview
- [x] Interactive D3 force-directed architecture graph
- [x] Dependency Explorer table view
- [x] Command palette integration

## Screenshots

### Architecture Graph
![Architecture Graph](extension/media/screenshot-graph.png)

### Chat Interface
![Chat Interface](extension/media/screenshot-chat.png)

### Failure Simulation
![Failure Simulation](extension/media/screenshot-simulation.png)

## Tech Stack

| Layer | Technology | Rationale |
|---|---|---|
| Extension | TypeScript + VS Code API | Native extension development |
| Dashboard | React + Vite + D3.js | Component reuse, fast HMR, flexible graph rendering |
| Backend | FastAPI (Python) | Async support, Pydantic schemas, fast iteration |
| Graph DB | Neo4j 5.x | Cypher for multi-hop traversal, native graph algorithms |
| Vector DB | ChromaDB | Local-first, zero infra, Python-native |
| LLM | Ollama | Fully local, no API cost, no data egress |
| Parsing | tree-sitter | Language-agnostic AST parsing |

## License

MIT
