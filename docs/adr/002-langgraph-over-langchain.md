# ADR 002: LangGraph Over LangChain for Agent Orchestration

## Status
Accepted (implementation deferred to Phase 2)

## Context
ArchMind uses 5 specialized agents. The Synthesis Agent must route user questions to the correct agent(s), collect their outputs, and assemble a final answer. This requires a stateful, potentially cyclic workflow — not a simple chain.

## Decision
Use **LangGraph** for agent orchestration in the Synthesis Agent (Phase 2+).

## Rationale

### Why LangGraph
- **Stateful graphs**: LangGraph supports stateful, cyclic agent workflows. A question like "What is the highest-risk service and what breaks if it fails?" requires routing to Graph Intelligence Agent, then Simulation Agent, then synthesizing both results.
- **Conditional routing**: LangGraph's conditional edges allow routing based on question classification without a fixed pipeline.
- **Persistence**: Built-in state checkpointing enables resumable workflows.

### Why NOT LangChain
- LangChain is designed for linear chains (prompt → LLM → output). It cannot express cyclic graphs where Agent A's output feeds back into Agent B.
- LangChain's "agents" are tool-calling loops, not multi-agent orchestration systems.
- LangGraph is LangChain's official successor for this use case.

### Why NOT Custom Framework
- Custom agent framework = more code to maintain, test, and debug.
- LangGraph is already well-tested for exactly this pattern.
- Reduces time-to-market by weeks.

## Consequences
- LangGraph dependency added in Phase 2.
- Synthesis Agent's routing logic implemented as a LangGraph state machine.
- Team must understand LangGraph's state/edge/node model.
