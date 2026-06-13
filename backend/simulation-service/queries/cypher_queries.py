# Downstream blast radius — correct direction: failed service → what it calls → what those call
BLAST_RADIUS_QUERY = """
MATCH path = (failed:Service {id: $node_id})-[:CALLS*1..10]->(downstream:Service)
WITH downstream,
     min(length(path)) AS min_hop,
     count(path) AS path_count
RETURN downstream.id AS service_id,
       downstream.name AS service_name,
       min_hop AS hop_count,
       path_count AS dependency_paths
ORDER BY min_hop ASC
"""

# Cascading failure — finds services that form failure chains
CASCADE_CHAIN_QUERY = """
MATCH path = (s1:Service)-[:CALLS*2..8]->(s2:Service)
WHERE s1.id = $node_id
WITH [node IN nodes(path) | node.name] AS chain,
     length(path) AS chain_length
RETURN chain, chain_length
ORDER BY chain_length DESC
LIMIT 10
"""

# Traffic surge — services upstream that will receive excess load
TRAFFIC_SURGE_QUERY = """
MATCH (surge_point:Service {id: $node_id})<-[:CALLS*1..5]-(upstream:Service)
WITH upstream, count(*) AS call_paths
RETURN upstream.id AS service_id,
       upstream.name AS service_name,
       call_paths AS incoming_load_multiplier
ORDER BY incoming_load_multiplier DESC
"""

# Dependency removal — what becomes unreachable if edge is deleted
DEPENDENCY_REMOVAL_QUERY = """
MATCH (source:Service {id: $source_id})-[r:CALLS]->(target:Service {id: $target_id})
MATCH (target)-[:CALLS*0..8]->(reachable:Service)
WHERE NOT (source)-[:CALLS*1..8]->(reachable) OR reachable.id = target.id
RETURN reachable.id AS service_id,
       reachable.name AS service_name,
       'unreachable' AS impact
"""

# Fetch single node for validation
NODE_EXISTS_QUERY = """
MATCH (s:Service {id: $node_id})
RETURN s.id AS id, s.name AS name
"""

# All service nodes for dropdown
ALL_SERVICES_QUERY = """
MATCH (s:Service)
RETURN s.id AS id, s.name AS name
ORDER BY s.name ASC
"""
