from pydantic import BaseModel
from typing import Literal

class BottleneckResult(BaseModel):
    service_name: str
    fan_in: int
    fan_out: int
    bottleneck_score: float
    severity: Literal["critical", "high", "medium", "low"]

class BottleneckAnalyzer:
    async def analyze(self, neo4j_client) -> list[BottleneckResult]:
        from queries.cypher_queries import BOTTLENECK_QUERY
        results = await neo4j_client.execute_read(BOTTLENECK_QUERY)
        
        analyzed = []
        for record in results:
            score = float(record["bottleneck_score"])
            if score > 20:
                severity = "critical"
            elif score > 10:
                severity = "high"
            elif score > 5:
                severity = "medium"
            else:
                severity = "low"
                
            analyzed.append(BottleneckResult(
                service_name=record["service"],
                fan_in=record["fan_in"],
                fan_out=record["fan_out"],
                bottleneck_score=score,
                severity=severity
            ))
        return analyzed
