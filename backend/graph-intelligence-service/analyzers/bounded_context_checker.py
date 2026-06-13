from pydantic import BaseModel

class BoundedContextViolation(BaseModel):
    service_name: str
    home_domain: str
    crossing_into_domains: list[str]
    violation_count: int
    confidence_score: float

class BoundedContextChecker:
    async def check(self, neo4j_client) -> list[BoundedContextViolation]:
        from queries.cypher_queries import BOUNDED_CONTEXT_QUERY
        results = await neo4j_client.execute_read(BOUNDED_CONTEXT_QUERY)
        
        violations = []
        for record in results:
            domains = record["crossing_into_domains"]
            violations.append(BoundedContextViolation(
                service_name=record["service"],
                home_domain=record["home_domain"],
                crossing_into_domains=domains,
                violation_count=len(domains),
                confidence_score=0.85
            ))
        return violations
