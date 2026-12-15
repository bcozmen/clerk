MATCH (d:Department)
OPTIONAL MATCH (p1:Person)-[r1]-(d)
OPTIONAL MATCH (p1)-[hd:HEADS_DEPARTMENT]->(d)

WITH collect(DISTINCT d) AS departments,
     collect(DISTINCT p1) AS deptPeople,
     collect(DISTINCT r1) AS deptRels,
     collect(DISTINCT hd) AS headsDepartmentRels

MATCH (t:Team)
OPTIONAL MATCH (p2:Person)-[r2]-(t)

WITH departments,
     deptPeople,
     deptRels,
     headsDepartmentRels,
     collect(DISTINCT t) AS teams,
     collect(DISTINCT p2) AS teamPeople,
     collect(DISTINCT r2) AS teamRels

MATCH (p:Person)

RETURN departments,
       teams,
       collect(DISTINCT p) AS people,
       deptRels,
       teamRels,
       headsDepartmentRels;
