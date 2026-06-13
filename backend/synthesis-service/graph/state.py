from typing import TypedDict, Literal

class Citation(TypedDict):
    source: Literal["vector", "graph", "metrics"]
    reference: str
    confidence_score: float

class ArchMindState(TypedDict):
    question: str
    intent: Literal["architecture_query", "failure_analysis", "debt_query", "general"] | None
    vector_results: list[dict]
    graph_results: dict
    graph_metrics: dict
    answer: str
    citations: list[Citation]
    confidence: float
    error: str | None
    fallback_mode: bool
