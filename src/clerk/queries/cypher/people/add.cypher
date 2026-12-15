MERGE (p:Person {email: $email})
ON CREATE SET
    p.name = $name
RETURN p;
