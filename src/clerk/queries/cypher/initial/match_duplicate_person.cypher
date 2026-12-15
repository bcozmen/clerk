MATCH (p1:Person), (p2:Person)
WHERE p1.name = p2.name
  AND elementId(p1) < elementId(p2)
RETURN
    p1 AS person1,
    p2 AS person2
ORDER BY p1.name
