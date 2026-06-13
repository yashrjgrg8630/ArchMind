import logging
from typing import List, Dict
from pydantic import BaseModel
import chromadb
from chromadb.config import Settings
from shared.ollama_client import OllamaClient

logger = logging.getLogger("archmind.chromadb")

class CodeChunk(BaseModel):
    id: str
    text: str
    metadata: dict

class SearchResult(BaseModel):
    chunk_id: str
    text: str
    metadata: dict
    distance: float
    confidence_score: float

class ChromaDBClient:
    def __init__(self, host: str, port: int, ollama_client: OllamaClient):
        self.ollama_client = ollama_client
        try:
            self.client = chromadb.HttpClient(host=host, port=port, settings=Settings(anonymized_telemetry=False))
            self.collection = self.client.get_or_create_collection(name="archmind_code_chunks")
        except Exception as e:
            logger.error("Failed to initialize ChromaDB client: %s", str(e))
            self.client = None
            self.collection = None

    async def upsert_chunks(self, chunks: List[CodeChunk]) -> None:
        if not self.collection:
            logger.warning("ChromaDB not initialized, skipping upsert.")
            return

        ids = []
        documents = []
        metadatas = []
        embeddings = []

        for chunk in chunks:
            try:
                embedding = await self.ollama_client.embed(chunk.text)
                ids.append(chunk.id)
                documents.append(chunk.text)
                metadatas.append(chunk.metadata)
                embeddings.append(embedding)
            except Exception as e:
                logger.error("Failed to embed chunk %s: %s", chunk.id, str(e))
                continue

        if ids:
            # Upsert into ChromaDB
            self.collection.upsert(
                ids=ids,
                documents=documents,
                metadatas=metadatas,
                embeddings=embeddings
            )
            logger.info("Upserted %d chunks into ChromaDB", len(ids))

    async def similarity_search(self, query: str, n_results: int = 5) -> List[SearchResult]:
        if not self.collection:
            logger.warning("ChromaDB not initialized, returning empty search results.")
            return []

        try:
            query_embedding = await self.ollama_client.embed(query)
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            
            search_results = []
            if results and "documents" in results and results["documents"] and results["documents"][0]:
                for i in range(len(results["documents"][0])):
                    distance = results["distances"][0][i] if "distances" in results and results["distances"] else 1.0
                    
                    if distance >= 0.8:
                        continue
                        
                    search_results.append(SearchResult(
                        chunk_id=results["ids"][0][i],
                        text=results["documents"][0][i],
                        metadata=results["metadatas"][0][i],
                        distance=distance,
                        confidence_score=round(max(0.0, min(1.0, 1.0 - distance)), 2)
                    ))
            
            return search_results
        except Exception as e:
            logger.error("Similarity search failed: %s", str(e))
            return []

    def health_check(self) -> bool:
        if not self.client:
            return False
        try:
            self.client.heartbeat()
            return True
        except Exception:
            return False

    def collection_count(self) -> int:
        if not self.collection:
            return 0
        try:
            return self.collection.count()
        except Exception:
            return 0
