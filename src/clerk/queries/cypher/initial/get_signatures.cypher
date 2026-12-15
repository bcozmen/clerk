MATCH (p:Person)-[:SIGNED]->(s:Signature)
RETURN
    p AS Person,
    collect(s) AS Signatures
