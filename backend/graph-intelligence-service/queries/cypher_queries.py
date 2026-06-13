BOTTLENECK_QUERY = """
MATCH (s:Service)
OPTIONAL MATCH (s)<-[:CALLS]-(caller:Service)
OPTIONAL MATCH (s)-[:CALLS]->(callee:Service)
WITH s, count(DISTINCT caller) AS fan_in, count(DISTINCT callee) AS fan_out
RETURN s.name AS service, fan_in, fan_out,
       (fan_in * fan_out) AS bottleneck_score
ORDER BY bottleneck_score DESC
"""

SPOF_QUERY = """
MATCH (s:Service)
WHERE NOT (s)-[:CALLS]->(:Service) AND size([(other:Service)-[:CALLS]->(s) | other]) > 2
RETURN s.name AS service, size([(other:Service)-[:CALLS]->(s) | other]) AS dependent_count
"""

CYCLE_QUERY = """
MATCH path = (s:Service)-[:CALLS*2..10]->(s)
WITH path, [node IN nodes(path) | node.name] AS cycle_nodes
RETURN DISTINCT cycle_nodes
LIMIT 20
"""

COUPLING_QUERY = """
MATCH (s:Service)
OPTIONAL MATCH (s)-[r]-()
WITH s, count(r) AS total_connections
RETURN s.name AS service, total_connections
ORDER BY total_connections DESC
"""

BOUNDED_CONTEXT_QUERY = """
MATCH (s:Service)-[:BELONGS_TO]->(d1:BusinessDomain)
MATCH (s)-[:CALLS]->(other:Service)-[:BELONGS_TO]->(d2:BusinessDomain)
WHERE d1 <> d2
RETURN s.name AS service, d1.name AS home_domain,
       collect(DISTINCT d2.name) AS crossing_into_domains
"""

GRAPH_CONTEXT_FOR_QUESTION = """
MATCH (s:Service)
OPTIONAL MATCH (s)-[:CALLS]->(called:Service)
OPTIONAL MATCH (s)-[:USES]->(db:Database)
OPTIONAL MATCH (s)-[:DEPENDS_ON]->(dep:ExternalDep)
RETURN s.name AS service,
       collect(DISTINCT called.name) AS calls,
       collect(DISTINCT db.name) AS databases,
       collect(DISTINCT dep.package_name) AS dependencies
LIMIT 30
"""
