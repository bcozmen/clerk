MATCH (n:{label} {id: $id})
SET n += $properties
RETURN n
