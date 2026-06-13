import os
import logging
from typing import List, Dict, Any
from pydantic import BaseModel

from shared.chromadb_client import ChromaDBClient, CodeChunk
from shared.ollama_client import OllamaClient
from parsers.base_parser import ParseResult

logger = logging.getLogger("archmind.embedding_writer")

class EmbeddingWriteResult(BaseModel):
    chunks_written: int
    files_processed: int
    errors: List[str]

class EmbeddingWriter:
    def __init__(self, chroma_client: ChromaDBClient, ollama_client: OllamaClient):
        self.chroma_client = chroma_client
        self.ollama_client = ollama_client
        self.window_size = 50
        self.overlap = 10

    async def write_embeddings(self, parse_results: List[ParseResult]) -> EmbeddingWriteResult:
        all_chunks: List[CodeChunk] = []
        files_processed = 0
        errors = []

        for result in parse_results:
            if result.errors:
                errors.extend(result.errors)
                continue

            for node in result.nodes:
                file_path = node.metadata.get("filepath") if node.metadata else None
                if not file_path or not os.path.isfile(file_path):
                    continue

                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                except Exception as e:
                    errors.append(f"Could not read {file_path}: {e}")
                    continue

                if not lines:
                    continue

                # Get service name from node if it's a Service, else default
                service_name = node.name if node.node_type == "Service" else "Unknown"

                # Chunking
                start_line = 0
                while start_line < len(lines):
                    end_line = min(start_line + self.window_size, len(lines))
                    chunk_text = "".join(lines[start_line:end_line])
                    
                    if chunk_text.strip():
                        chunk_id = f"{file_path}::{start_line + 1}-{end_line}"
                        
                        chunk = CodeChunk(
                            id=chunk_id,
                            text=chunk_text,
                            metadata={
                                "file_path": file_path,
                                "service_name": service_name,
                                "language": "unknown", # Could be inferred
                                "node_type": node.node_type
                            }
                        )
                        all_chunks.append(chunk)

                    start_line += (self.window_size - self.overlap)
                
                files_processed += 1

        if all_chunks:
            try:
                await self.chroma_client.upsert_chunks(all_chunks)
            except Exception as e:
                errors.append(f"Failed to upsert chunks: {e}")
                logger.error("Failed to upsert chunks: %s", str(e))

        return EmbeddingWriteResult(
            chunks_written=len(all_chunks),
            files_processed=files_processed,
            errors=errors
        )
