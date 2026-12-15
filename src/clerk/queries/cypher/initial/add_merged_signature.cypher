MATCH (p:Person {email: $email})
MERGE (s:Signature {content: $content})
MERGE (p)-[:SIGNED]->(s)
