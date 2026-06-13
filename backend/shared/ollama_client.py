import logging
import httpx

logger = logging.getLogger("archmind.ollama")

class OllamaUnavailableError(Exception):
    pass

class OllamaClient:
    def __init__(self, host: str, port: int):
        self.base_url = f"http://{host}:{port}"

    async def embed(self, text: str, model: str = "nomic-embed-text") -> list[float]:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": model, "prompt": text}
                )
                response.raise_for_status()
                return response.json().get("embedding", [])
        except Exception as e:
            logger.error("Failed to generate embeddings via Ollama: %s", str(e))
            raise OllamaUnavailableError(f"Ollama unavailable: {e}") from e

    async def generate(self, prompt: str, model: str = "llama3:8b") -> str:
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={"model": model, "prompt": prompt, "stream": False}
                )
                response.raise_for_status()
                return response.json().get("response", "")
        except Exception as e:
            logger.error("Failed to generate text via Ollama: %s", str(e))
            raise OllamaUnavailableError(f"Ollama unavailable: {e}") from e

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                tags = response.json().get("models", [])
                model_names = [model["name"] for model in tags]
                return any("llama3:8b" in name for name in model_names) and any("nomic-embed-text" in name for name in model_names)
        except Exception as e:
            logger.warning("Ollama health check failed: %s", str(e))
            return False
