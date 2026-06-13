from pydantic import BaseModel
from typing import Literal
from datetime import datetime
from queries.cypher_queries import BLAST_RADIUS_QUERY, NODE_EXISTS_QUERY

class AffectedService(BaseModel):
    service_id: str
    service_name: str
    hop_count: int
    severity: Literal["critical", "high", "medium"]
    dependency_paths: int      # number of paths through which it is affected
    confidence_score: float    # 1.0 / hop_count

class BlastRadiusResult(BaseModel):
    trigger_service_id: str
    trigger_service_name: str
    affected_services: list[AffectedService]
    total_affected: int
    max_severity: Literal["critical", "high", "medium", "none"]
    estimated_recovery_order: list[str]  # service names in order to restore
    confidence_score: float
    simulation_timestamp: datetime

class NodeNotFoundError(Exception):
    pass

class BlastRadiusSimulator:
    async def simulate(self, neo4j_client, node_id: str) -> BlastRadiusResult:
        # 1. Validate node exists
        result = await neo4j_client.execute_query(NODE_EXISTS_QUERY, {"node_id": node_id})
        if not result or not result[0]:
            raise NodeNotFoundError(f"Service {node_id} not found in knowledge graph")
        
        trigger_node_name = result[0]["name"]
        
        # 2. Run BLAST_RADIUS_QUERY
        records = await neo4j_client.execute_query(BLAST_RADIUS_QUERY, {"node_id": node_id})
        
        affected_services = []
        max_severity = "none"
        severity_rank = {"none": 0, "medium": 1, "high": 2, "critical": 3}
        
        for record in records:
            if not record: continue
            hop_count = record["hop_count"]
            
            # 3. Map hop_count to severity
            if hop_count == 1:
                severity = "critical"
            elif hop_count == 2:
                severity = "high"
            else:
                severity = "medium"
                
            if severity_rank[severity] > severity_rank[max_severity]:
                max_severity = severity
                
            # 4. Compute confidence_score
            confidence_score = 1.0 / hop_count
            
            affected_services.append(AffectedService(
                service_id=record["service_id"],
                service_name=record["service_name"],
                hop_count=hop_count,
                severity=severity,
                dependency_paths=record["dependency_paths"],
                confidence_score=confidence_score
            ))
                
        # 5. Return BlastRadiusResult
        total_affected = len(affected_services)
        confidence = sum(s.confidence_score for s in affected_services) / total_affected if total_affected > 0 else 1.0
        
        # Sort by hop_count descending (deepest downstream first), then add trigger service
        sorted_by_hop_desc = sorted(affected_services, key=lambda x: x.hop_count, reverse=True)
        estimated_recovery_order = [s.service_name for s in sorted_by_hop_desc] + [trigger_node_name]
        
        return BlastRadiusResult(
            trigger_service_id=node_id,
            trigger_service_name=trigger_node_name,
            affected_services=affected_services,
            total_affected=total_affected,
            max_severity=max_severity,
            estimated_recovery_order=estimated_recovery_order,
            confidence_score=confidence,
            simulation_timestamp=datetime.now()
        )
