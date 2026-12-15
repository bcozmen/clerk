MATCH (n:{label} {{property}: $unique_property})
SET n:{new_label}
RETURN n;
