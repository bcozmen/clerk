MATCH (person:Person {email: $email})-[relationship]-(other)
RETURN
    type(relationship) AS relationship_type,
    startNode(relationship) = person AS person_is_source,
    labels(other) AS other_labels,
    properties(other) AS other_properties,
    properties(relationship) AS relationship_properties