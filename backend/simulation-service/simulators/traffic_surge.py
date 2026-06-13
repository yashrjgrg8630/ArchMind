from pydantic import BaseModel
from typing import Literal
from queries.cypher_queries import TRAFFIC_SURGE_QUERY

class UpstreamImpact(BaseModel):
    service_name: str
    load_increase_factor: float
    risk_level: Literal["overload", "degraded", "stable"]
    # overload: factor > 5x, degraded: > 2x, stable: rest

class TrafficSurgeResult(BaseModel):
    surge_point: str
    surge_multiplier: float
    affected_upstream: list[UpstreamImpact]

class TrafficSurgeSimulator:
    async def simulate(self, neo4j_client, node_id: str, surge_multiplier: float = 10.0) -> TrafficSurgeResult:
        records = await neo4j_client.execute_query(TRAFFIC_SURGE_QUERY, {"node_id": node_id})
        impacts = []
        for record in records:
            if not record: continue
            call_paths = record["incoming_load_multiplier"]
            # Multiply each upstream service's load by surge_multiplier / call_paths
            load_increase_factor = surge_multiplier / call_paths
            
            if load_increase_factor > 5.0:
                risk_level = "overload"
            elif load_increase_factor > 2.0:
                risk_level = "degraded"
            else:
                risk_level = "stable"
            
            impacts.append(UpstreamImpact(
                service_name=record["service_name"],
                load_increase_factor=load_increase_factor,
                risk_level=risk_level
            ))
                
        return TrafficSurgeResult(
            surge_point=node_id,
            surge_multiplier=surge_multiplier,
            affected_upstream=impacts
        )
