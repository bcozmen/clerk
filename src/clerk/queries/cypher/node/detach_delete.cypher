MATCH (n:{label} {{property}: $unique_property})
DETACH DELETE n
RETURN count(*) AS deleted