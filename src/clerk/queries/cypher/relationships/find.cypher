MATCH (source:{source_label})-[r:{relationship_type}]->(target:{target_label})
WHERE all(key IN keys($source_properties)
    WHERE source[key] = $source_properties[key])
AND all(key IN keys($target_properties)
    WHERE target[key] = $target_properties[key])
RETURN source, r, target;