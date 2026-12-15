MATCH (p:Person)
WHERE p.job_title IS NOT NULL
  AND NOT (p)-[:BELONGS_TO_DEPARTMENT]-(:Department)
RETURN p
ORDER BY p.name;