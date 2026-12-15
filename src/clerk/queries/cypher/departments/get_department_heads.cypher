MATCH (p:Person)-[r:BELONGS_TO_DEPARTMENT]->(d:Department)
WHERE toLower(p.job_title) CONTAINS 'director'
   OR toLower(p.job_title) CONTAINS 'manager'
   OR toLower(p.seniority) CONTAINS 'director'
   OR toLower(p.seniority) CONTAINS 'manager'
RETURN collect({
    person: p,
    relationship: r,
    department: d
}) AS results;
