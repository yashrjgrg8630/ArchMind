# ADR 003: Ollama for Local LLM Inference

## Status
Accepted (active usage deferred to Phase 2)

## Context
ArchMind's Synthesis Agent needs an LLM to generate natural-language answers grounded in graph evidence. The LLM must be able to process structured JSON (graph subgraphs, metrics) and produce cited responses.

## Decision
Use **Ollama** running locally for all LLM inference. Default model: `llama3:8b`.

## Rationale

### Why Ollama
- **Fully local**: No data leaves the developer's machine. Critical for private/enterprise codebases.
- **No API cost**: Zero marginal cost per query. Unlimited usage during development and demos.
- **No API key management**: Eliminates secret rotation, rate limiting, and quota management.
- **Docker-native**: Runs as a Docker container alongside other backend services.
- **Model flexibility**: Can swap models (codestral for code-heavy tasks, llama3:70b for GPU-equipped machines) without code changes.

### Why NOT OpenAI API
- Costs money (~$0.01–0.03 per query at scale).
- Sends codebase context to external servers — unacceptable for enterprise/private repos.
- Requires API key management and secret rotation.
- Rate limits during high-usage periods.

### Why NOT Anthropic / Google AI
- Same cloud dependency and data egress concerns as OpenAI.
- Adds vendor lock-in to extension configuration.

## Consequences
- Users need sufficient RAM (8GB minimum for llama3:8b, 32GB+ for 70b).
- First model pull requires ~4GB download.
- Inference speed depends on local hardware (CPU vs GPU).
- Extension must handle "Ollama not ready" gracefully (model not pulled, service starting).
- Docker Compose includes Ollama service with persistent volume for downloaded models.
