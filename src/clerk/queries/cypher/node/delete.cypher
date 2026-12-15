MATCH (n:{label} {{property}: $unique_property})
DELETE n
RETURN count(*) AS deleted
