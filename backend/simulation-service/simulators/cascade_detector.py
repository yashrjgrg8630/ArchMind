from pydantic import BaseModel
from typing import Literal
from queries.cypher_queries import CASCADE_CHAIN_QUERY

class CascadeChain(BaseModel):
    chain: list[str]           # service names in cascade order
    chain_length: int
    severity: Literal["critical", "warning"]
    # critical: chain_length <= 3, warning: rest

class CascadeDetector:
    async def detect(self, neo4j_client, node_id: str) -> list[CascadeChain]:
        records = await neo4j_client.execute_query(CASCADE_CHAIN_QUERY, {"node_id": node_id})
        chains = []
        for record in records:
            if not record: continue
            chain_length = record["chain_length"]
            severity = "critical" if chain_length <= 3 else "warning"
            chains.append(CascadeChain(
                chain=record["chain"],
                chain_length=chain_length,
                severity=severity
            ))
        return chains
