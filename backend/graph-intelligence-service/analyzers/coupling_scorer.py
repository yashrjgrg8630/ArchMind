from pydantic import BaseModel

class CouplingResult(BaseModel):
    service_name: str
    total_connections: int
    coupling_score: float

class CouplingScorer:
    async def score(self, neo4j_client) -> list[CouplingResult]:
        from queries.cypher_queries import COUPLING_QUERY
        results = await neo4j_client.execute_read(COUPLING_QUERY)
        
        max_connections = 1
        for r in results:
            if r["total_connections"] > max_connections:
                max_connections = r["total_connections"]
                
        scored = []
        for record in results:
            conns = record["total_connections"]
            scored.append(CouplingResult(
                service_name=record["service"],
                total_connections=conns,
                coupling_score=round(conns / max_connections, 2)
            ))
        return scored
