"""Shared Neo4j driver wrapper for all ArchMind backend services.

Provides connection pooling, retry logic, health checks, and typed
read/write transaction helpers.
"""

import asyncio
import logging
import os
from typing import Any

from neo4j import AsyncGraphDatabase, AsyncDriver, AsyncSession

logger = logging.getLogger("archmind.neo4j")


class Neo4jClient:
    """Async Neo4j driver wrapper with connection pooling and retry logic."""

    def __init__(
        self,
        uri: str | None = None,
        user: str | None = None,
        password: str | None = None,
        max_connection_pool_size: int = 50,
    ) -> None:
        self._uri = uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self._user = user or os.getenv("NEO4J_USER", "neo4j")
        self._password = password or os.getenv("NEO4J_PASSWORD", "archmind-local")
        self._max_pool_size = max_connection_pool_size
        self._driver: AsyncDriver | None = None

    async def connect(self, max_retries: int = 10, retry_delay: float = 3.0) -> None:
        """Connect to Neo4j with retry logic.

        Args:
            max_retries: Maximum number of connection attempts.
            retry_delay: Seconds between retries.
        """
        for attempt in range(1, max_retries + 1):
            try:
                self._driver = AsyncGraphDatabase.driver(
                    self._uri,
                    auth=(self._user, self._password),
                    max_connection_pool_size=self._max_pool_size,
                )
                # Verify connectivity
                await self._driver.verify_connectivity()
                logger.info(
                    "Connected to Neo4j at %s (attempt %d/%d)",
                    self._uri,
                    attempt,
                    max_retries,
                )
                return
            except Exception as e:
                logger.warning(
                    "Neo4j connection attempt %d/%d failed: %s",
                    attempt,
                    max_retries,
                    str(e),
                )
                if attempt < max_retries:
                    await asyncio.sleep(retry_delay)
                else:
                    logger.error(
                        "Failed to connect to Neo4j after %d attempts", max_retries
                    )
                    raise ConnectionError(
                        f"Could not connect to Neo4j at {self._uri} "
                        f"after {max_retries} attempts: {e}"
                    ) from e

    async def close(self) -> None:
        """Close the Neo4j driver and release all connections."""
        if self._driver:
            await self._driver.close()
            self._driver = None
            logger.info("Neo4j connection closed")

    def _ensure_driver(self) -> AsyncDriver:
        """Ensure the driver is initialized."""
        if self._driver is None:
            raise RuntimeError(
                "Neo4j driver not initialized. Call connect() first."
            )
        return self._driver

    async def execute_read(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Execute a read transaction and return results as list of dicts.

        Args:
            query: Cypher query string.
            params: Query parameters.

        Returns:
            List of result records as dictionaries.
        """
        driver = self._ensure_driver()
        try:
            async with driver.session() as session:
                result = await session.run(query, params or {})
                records = await result.data()
                return records
        except Exception as e:
            logger.error(
                "Neo4j read query failed: %s | Query: %s | Params: %s",
                str(e),
                query[:200],
                str(params)[:200],
            )
            raise

    async def execute_write(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Execute a write transaction and return results as list of dicts.

        Args:
            query: Cypher query string.
            params: Query parameters.

        Returns:
            List of result records as dictionaries.
        """
        driver = self._ensure_driver()
        try:
            async with driver.session() as session:
                result = await session.run(query, params or {})
                records = await result.data()
                return records
        except Exception as e:
            logger.error(
                "Neo4j write query failed: %s | Query: %s | Params: %s",
                str(e),
                query[:200],
                str(params)[:200],
            )
            raise

    async def execute_write_transaction(
        self, queries: list[tuple[str, dict[str, Any] | None]]
    ) -> None:
        """Execute multiple write queries in a single transaction.

        All queries succeed or all are rolled back.

        Args:
            queries: List of (query_string, params_dict) tuples.
        """
        driver = self._ensure_driver()

        async def _tx_work(tx: Any) -> None:
            for query, params in queries:
                await tx.run(query, params or {})

        try:
            async with driver.session() as session:
                await session.execute_write(_tx_work)
        except Exception as e:
            logger.error(
                "Neo4j transaction failed (rolled back): %s | Queries: %d",
                str(e),
                len(queries),
            )
            raise

    async def health_check(self) -> dict[str, Any]:
        """Check Neo4j connectivity and return basic stats.

        Returns:
            Dict with 'connected' (bool) and 'node_count' (int).
        """
        try:
            driver = self._ensure_driver()
            await driver.verify_connectivity()
            result = await self.execute_read("MATCH (n) RETURN count(n) AS cnt")
            node_count = result[0]["cnt"] if result else 0
            return {"connected": True, "node_count": node_count}
        except Exception as e:
            logger.warning("Neo4j health check failed: %s", str(e))
            return {"connected": False, "node_count": 0}
