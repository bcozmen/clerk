MATCH (source:{source_label} {{source_property}: $source_value})
MATCH (target:{target_label} {{target_property}: $target_value})
MERGE (source)-[r:{relationship_type}]->(target)
ON CREATE SET r += $properties
RETURN r;
