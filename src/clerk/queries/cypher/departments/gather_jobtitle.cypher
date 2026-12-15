MATCH (d:Department)
OPTIONAL MATCH (p:Person)-[]-(d)

RETURN
    d,
    collect(DISTINCT p) AS people,
    collect(DISTINCT p.job_title) AS uniqueJobTitles
ORDER BY d.name;
