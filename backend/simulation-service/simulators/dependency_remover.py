from pydantic import BaseModel
from typing import Literal
from queries.cypher_queries import DEPENDENCY_REMOVAL_QUERY

class DependencyRemovalResult(BaseModel):
    source_service: str
    target_service: str
    unreachable_services: list[str]
    impact_level: Literal["critical", "high", "low"]
    # critical: unreachable > 3, high: > 1, low: 0-1

class DependencyRemover:
    async def simulate(self, neo4j_client, source_id: str, target_id: str) -> DependencyRemovalResult:
        records = await neo4j_client.execute_query(DEPENDENCY_REMOVAL_QUERY, {"source_id": source_id, "target_id": target_id})
        unreachable = []
        for record in records:
            if not record: continue
            unreachable.append(record["service_name"])
                
        count = len(unreachable)
        if count > 3:
            impact_level = "critical"
        elif count > 1:
            impact_level = "high"
        else:
            impact_level = "low"
            
        return DependencyRemovalResult(
            source_service=source_id,
            target_service=target_id,
            unreachable_services=unreachable,
            impact_level=impact_level
        )
