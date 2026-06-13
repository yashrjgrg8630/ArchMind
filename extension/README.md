<div align="center">
  
# 🧠 ArchMind for Visual Studio Code

**Architecture-aware AI starts here**

[![VS Code](https://img.shields.io/badge/VS%20Code-007ACC?style=for-the-badge&logo=visual-studio-code&logoColor=white)](#)
[![Neo4j](https://img.shields.io/badge/Neo4j-018bff?style=for-the-badge&logo=neo4j&logoColor=white)](#)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](#)
[![Local LLM](https://img.shields.io/badge/Privacy-100%25%20Local-success?style=for-the-badge)](#)

> **Total codebase comprehension, surfaced directly to your AI tools in Visual Studio Code.**

</div>

---

ArchMind brings the power of structural reasoning and **AI-driven architecture intelligence** right to your code editor. No more getting lost in monolithic spaghetti code or tangled microservices. ArchMind analyzes your entire workspace and uses that structural context to provide interactive visualizations, blast radius simulations, and architecture-aware AI chat.

## ✨ Key Benefits

### 🤖 Smarter AI Architect
ArchMind combines static analysis with an embedded **RAG pipeline (Graph + Vector)**. 
Ask things like:
> _"How does the authentication service connect to the database?"_ 

You'll get answers based on your actual codebase structure, dependencies, and real code implementation, rather than generic AI guesses.

### 🚀 Faster Onboarding & Fewer Regressions
Pinpoint complex dependencies and visualize how services interact through an automatically generated, **interactive D3.js node network graph** of your workspace. Zoom, pan, and click nodes to explore their properties and relationships.

### 💥 Context‑Aware Blast Radius Simulation
From tracking technical debt to preventing cascading failures, ArchMind’s **Simulation Mode** analyzes the downstream impact if a specific service or component were to fail. Instantly see which dependencies are tightly coupled and at risk.

### 🛡️ Enterprise-Grade Authentication
ArchMind supports multi-tenant teams! You can secure your workspace and cloud deployments with our new **Authentication System**.
- 🐙 **1-Click GitHub Login**: Natively integrates with VS Code's Authentication Provider.
- 🔑 **Custom Accounts**: Secure signup and login powered by bcrypt and JWTs.
- 🗄️ **PostgreSQL Backend**: User profiles are safely stored in a local Postgres database.

### 🔒 Zero Data Leakage
Works entirely locally! Your proprietary source code **never** leaves your machine. 
ArchMind seamlessly integrates with:
- 🔵 **Neo4j** for graph data
- 🟠 **ChromaDB** for vector embeddings
- 🦙 **Ollama** for running local LLMs
- 🐘 **PostgreSQL** for user authentication

---

## 🛠️ What ArchMind Does

- 🔍 **Captures a structural snapshot** of your codebase, mapping APIs, microservices, and file dependencies.
- 🧠 **Feeds architectural context** to an embedded AI Architect, allowing it to reason about the system as a whole.
- 📊 **Delivers interactive graphs**, technical debt forecasts, and failure simulations grounded in your architecture.

---

## ⚙️ How It Works (The Engine)

Under the hood, ArchMind runs a sophisticated local backend composed of specialized microservices:
1. **Ingestion Service**: Parses your source code (Python, Java, JavaScript, TypeScript) using Abstract Syntax Trees (ASTs) to extract classes, functions, and API routes.
2. **Graph Intelligence Service**: Maps the extracted entities into a Neo4j Knowledge Graph, connecting nodes with edges like `CALLS`, `IMPLEMENTS`, and `DEPENDS_ON`.
3. **Synthesis Service**: Acts as the brain. It receives natural language questions, translates them into graph traversal queries (Cypher), retrieves vector embeddings, and uses a local Ollama model to synthesize the final architectural answer.

---

## 🏁 Get Started in 4 Easy Steps

1. 📂 **Open a Project** in your IDE (supports monoliths and microservices).
2. 🖱️ **Click the ArchMind icon** in the left Activity Bar to open the ArchMind sidebar.
3. 🚀 **Click "Ingest Codebase"** to map out your architecture into the local Neo4j graph and ChromaDB vector store.
4. 🧭 **Explore** the Service Graph, Chat with the Architect, or run a Simulation using the tabbed interface.

---

## 🔧 Configuration

ArchMind allows you to customize the backend connections if you are running the backend services on different ports or remote servers. In your VS Code settings, you can adjust:
- `archmind.backend.ingestionUrl`: The URL of the ingestion service (default: `http://localhost:8001`)
- `archmind.backend.graphUrl`: The URL of the graph intelligence service (default: `http://localhost:8002`)
- `archmind.docker.autoStart`: Toggle whether the extension should attempt to spin up the Docker Compose backend automatically.

---

## 🤝 Contributing
We welcome contributions to ArchMind! Whether you are writing new language parsers, improving the D3 visualizations, or optimizing the Cypher queries, your PRs are always welcome. Please see `CONTRIBUTING.md` in our repository for development guidelines.
