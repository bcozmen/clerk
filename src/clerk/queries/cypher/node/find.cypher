MATCH (n:{label})
WHERE all(key IN keys($properties)
    WHERE n[key] = $properties[key])
RETURN n
