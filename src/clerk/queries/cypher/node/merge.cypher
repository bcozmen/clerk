MERGE (p:{label} {{property}: $unique_property})
SET p += $properties
RETURN p;