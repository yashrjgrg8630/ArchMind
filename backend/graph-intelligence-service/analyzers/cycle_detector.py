from pydantic import BaseModel
from typing import Literal

class CycleResult(BaseModel):
    cycle_nodes: list[str]
    cycle_length: int
    severity: Literal["critical", "warning"]

class CycleDetector:
    async def detect(self, neo4j_client) -> list[CycleResult]:
        from queries.cypher_queries import CYCLE_QUERY
        results = await neo4j_client.execute_read(CYCLE_QUERY)
        
        detected = []
        for record in results:
            nodes = record["cycle_nodes"]
            length = len(nodes)
            severity = "critical" if length <= 3 else "warning"
            
            detected.append(CycleResult(
                cycle_nodes=nodes,
                cycle_length=length,
                severity=severity
            ))
        return detected
