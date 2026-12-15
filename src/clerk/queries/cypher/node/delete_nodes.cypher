MATCH (n:{label})
DELETE n
RETURN count(*) AS deleted
