# All services with structural metrics
SERVICES_WITH_METRICS_QUERY = """
MATCH (s:Service)
OPTIONAL MATCH (s)<-[:CALLS]-(caller:Service)
OPTIONAL MATCH (s)-[:CALLS]->(callee:Service)
OPTIONAL MATCH (s)-[:DEPENDS_ON]->(dep:ExternalDep)
WITH s,
     count(DISTINCT caller) AS fan_in,
     count(DISTINCT callee) AS fan_out,
     count(DISTINCT dep) AS dep_count,
     s.file_paths AS file_paths
RETURN s.id AS service_id,
       s.name AS service_name,
       s.language AS language,
       fan_in,
       fan_out,
       dep_count,
       file_paths,
       (fan_in * fan_out) AS raw_coupling
ORDER BY raw_coupling DESC
"""

# GraphSnapshot history for time-series forecasting
SNAPSHOT_HISTORY_QUERY = """
MATCH (snap:GraphSnapshot)
RETURN snap.id AS snapshot_id,
       snap.timestamp AS timestamp,
       snap.service_count AS service_count,
       snap.edge_count AS edge_count
ORDER BY snap.timestamp ASC
"""

# Debt snapshots for trajectory
DEBT_SNAPSHOT_HISTORY_QUERY = """
MATCH (ds:DebtSnapshot)
WHERE ds.workspace_path = $workspace_path
RETURN ds.timestamp AS timestamp,
       ds.service_scores AS service_scores
ORDER BY ds.timestamp ASC
"""
