"""ArchMind Ingestion Service — FastAPI Application.

Parses workspace files, extracts architecture information, and writes
a knowledge graph to Neo4j.

Endpoints:
    POST /ingest          — Full workspace ingestion
    GET  /health          — Health check
    GET  /graph/summary   — Node/edge counts by type
    GET  /graph/nodes     — Fetch nodes (optionally filtered by type)
    GET  /graph/edges     — Fetch edges (optionally filtered by source)
    GET  /graph/full      — Full graph for D3 visualization
    DELETE /graph         — Reset entire graph
"""

import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

# Add shared package to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.neo4j_client import Neo4jClient
from shared.schemas.events import (
    GraphSummary,
    HealthStatus,
    IngestionRequest,
    IngestionResult,
)
from parsers import ALL_PARSERS, BaseParser
from writers.graph_writer import GraphWriter

# ──────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("archmind.ingestion")

# ──────────────────────────────────────────────
# Global state
# ──────────────────────────────────────────────

neo4j_client = Neo4jClient()
graph_writer: GraphWriter | None = None

# Directories/files to skip during ingestion
SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".venv", "venv", "env",
    ".tox", ".mypy_cache", ".pytest_cache", "dist", "build",
    ".next", ".nuxt", "target", ".gradle", ".idea", ".vscode",
    ".terraform", ".terragrunt-cache", "vendor", "coverage",
    "htmlcov", ".eggs", "*.egg-info",
}

SKIP_FILES = {".DS_Store", "Thumbs.db", ".gitkeep"}

MAX_FILE_SIZE = 1_000_000  # 1 MB — skip very large files


# ──────────────────────────────────────────────
# Lifespan
# ──────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup: connect to Neo4j. Shutdown: close connection."""
    global graph_writer
    logger.info("Starting Ingestion Service...")
    await neo4j_client.connect()
    graph_writer = GraphWriter(neo4j_client)
    logger.info("Ingestion Service ready")
    yield
    logger.info("Shutting down Ingestion Service...")
    await neo4j_client.close()


# ──────────────────────────────────────────────
# FastAPI App
# ──────────────────────────────────────────────

app = FastAPI(
    title="ArchMind Ingestion Service",
    description="Parses workspace files and writes architecture knowledge graph to Neo4j.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────
# Helper Functions
# ──────────────────────────────────────────────


def _get_writer() -> GraphWriter:
    """Get the graph writer, raising 503 if not initialized."""
    if graph_writer is None:
        raise HTTPException(
            status_code=503,
            detail="Neo4j connection not established. Service is starting.",
        )
    return graph_writer


def _should_skip_dir(dirname: str) -> bool:
    """Check if a directory should be skipped during traversal."""
    return dirname in SKIP_DIRS or dirname.startswith(".")


def _should_skip_file(filename: str) -> bool:
    """Check if a file should be skipped during parsing."""
    return filename in SKIP_FILES


def _discover_files(workspace_path: str) -> list[str]:
    """Walk the workspace directory and return all parseable file paths."""
    files: list[str] = []
    for root, dirs, filenames in os.walk(workspace_path):
        # Filter out directories to skip (modifies in-place for os.walk)
        dirs[:] = [d for d in dirs if not _should_skip_dir(d)]

        for filename in filenames:
            if _should_skip_file(filename):
                continue
            filepath = os.path.join(root, filename)
            try:
                if os.path.getsize(filepath) > MAX_FILE_SIZE:
                    continue
            except OSError:
                continue
            files.append(filepath)

    return files


def _instantiate_parsers() -> list[BaseParser]:
    """Create one instance of each registered parser."""
    return [ParserClass() for ParserClass in ALL_PARSERS]


def _resolve_workspace_path(path: str) -> str:
    """Resolve the workspace path, handling Docker Desktop and WSL mount mappings."""
    if os.path.exists(path):
        return path

    prefixes = ["/host_fs", "/host_fs/run/desktop/mnt/host"]
    
    desktop_path = None
    if path.startswith("/mnt/"):
        desktop_path = path[4:]
        
    for prefix in prefixes:
        candidate = f"{prefix}{path}"
        if os.path.exists(candidate):
            return candidate
            
        if desktop_path:
            candidate = f"{prefix}{desktop_path}"
            if os.path.exists(candidate):
                return candidate

    return path


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────


@app.post("/ingest", response_model=IngestionResult)
async def ingest_workspace(request: IngestionRequest) -> IngestionResult:
    """Ingest a workspace: parse all files and write knowledge graph to Neo4j."""
    writer = _get_writer()
    workspace_path = request.workspace_path
    actual_path = _resolve_workspace_path(workspace_path)

    if not os.path.isdir(actual_path):
        raise HTTPException(
            status_code=400,
            detail=f"Workspace path does not exist or is not a directory: {workspace_path}",
        )

    logger.info("Starting ingestion of workspace: %s (mapped to %s)", workspace_path, actual_path)

    # Discover files
    files = _discover_files(actual_path)
    logger.info("Discovered %d files in workspace", len(files))

    # Instantiate parsers
    parsers = _instantiate_parsers()

    # Parse each file with matching parser(s)
    from parsers.base_parser import ParseResult

    all_results: list[ParseResult] = []
    files_for_embeddings: list[tuple[str, str]] = []
    files_parsed = 0

    for filepath in files:
        # Make path relative for display but keep absolute for parsing
        rel_path = os.path.relpath(filepath, actual_path)

        for parser in parsers:
            if parser.can_parse(filepath) or parser.can_parse(rel_path):
                try:
                    with open(filepath, "rb") as f:
                        content = f.read()
                    result = parser.parse(rel_path, content)
                    all_results.append(result)
                    files_parsed += 1
                    
                    try:
                        content_str = content.decode("utf-8")
                        files_for_embeddings.append((rel_path, content_str))
                    except UnicodeDecodeError:
                        pass
                        
                    logger.debug(
                        "Parsed %s with %s: %d nodes, %d edges",
                        rel_path,
                        parser.__class__.__name__,
                        len(result.nodes),
                        len(result.edges),
                    )
                except Exception as e:
                    logger.error("Error parsing %s: %s", rel_path, str(e))
                    all_results.append(
                        ParseResult(errors=[f"Parse error in {rel_path}: {str(e)}"])
                    )
                break  # Only use first matching parser

    # Write to Neo4j
    try:
        write_result = await writer.write(
            all_results,
            workspace_path=workspace_path,
            trigger=request.trigger,
        )
    except Exception as e:
        logger.error("Failed to write graph to Neo4j: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))

    # Write to ChromaDB
    try:
        from writers.embedding_writer import EmbeddingWriter
        from shared.chromadb_client import ChromaDBClient
        from shared.ollama_client import OllamaClient
        
        ollama_host = os.getenv("OLLAMA_HOST", "ollama")
        ollama_port = int(os.getenv("OLLAMA_PORT", "11434"))
        chroma_host = os.getenv("CHROMA_HOST", "chromadb")
        chroma_port = int(os.getenv("CHROMA_PORT", "8000"))
        
        ollama_client = OllamaClient(host=ollama_host, port=ollama_port)
        chroma_client = ChromaDBClient(host=chroma_host, port=chroma_port, ollama_client=ollama_client)
        
        embedding_writer = EmbeddingWriter(chroma_client=chroma_client, ollama_client=ollama_client)
        embed_result = await embedding_writer.write_embeddings(all_results)
        logger.info("ChromaDB Upsert: %d chunks written from %d files", embed_result.chunks_written, embed_result.files_processed)
    except Exception as e:
        logger.error("Failed to write embeddings to ChromaDB: %s", str(e))
        # Don't fail the whole ingestion if embedding fails

    logger.info(
        "Ingestion complete: %d services, %d edges, %d files parsed",
        write_result["services_found"],
        write_result["edges_found"],
        files_parsed,
    )

    return IngestionResult(
        snapshot_id=write_result["snapshot_id"],
        timestamp=datetime.now(timezone.utc),
        services_found=write_result["services_found"],
        edges_found=write_result["edges_found"],
        files_parsed=files_parsed,
        errors=write_result["errors"],
    )


@app.get("/health", response_model=HealthStatus)
async def health_check() -> HealthStatus:
    """Check service and Neo4j health."""
    health = await neo4j_client.health_check()
    return HealthStatus(
        status="ok" if health["connected"] else "degraded",
        neo4j_connected=health["connected"],
        node_count=health["node_count"],
    )


@app.get("/graph/summary", response_model=GraphSummary)
async def get_graph_summary() -> GraphSummary:
    """Get summary of the current knowledge graph."""
    writer = _get_writer()
    summary = await writer.get_summary()
    return GraphSummary(**summary)


@app.get("/graph/nodes")
async def get_graph_nodes(
    type: str | None = Query(None, description="Filter by node type (e.g., Service, Database)")
) -> list[dict]:
    """Fetch all nodes, optionally filtered by type."""
    writer = _get_writer()
    return await writer.get_all_nodes(node_type=type)


@app.get("/graph/edges")
async def get_graph_edges(
    source_id: str | None = Query(None, description="Filter by source node ID")
) -> list[dict]:
    """Fetch all edges, optionally filtered by source node."""
    writer = _get_writer()
    return await writer.get_all_edges(source_id=source_id)


@app.get("/graph/full")
async def get_full_graph() -> dict:
    """Get the complete graph for D3 visualization."""
    writer = _get_writer()
    return await writer.get_full_graph()


@app.delete("/graph")
async def reset_graph() -> dict:
    """Delete all nodes and edges from the knowledge graph."""
    writer = _get_writer()
    result = await writer.clear_graph()
    logger.info("Graph reset: %d nodes removed", result["nodes_removed"])
    return result
