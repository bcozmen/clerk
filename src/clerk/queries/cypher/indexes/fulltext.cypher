CREATE FULLTEXT INDEX {index_name} IF NOT EXISTS
FOR (d:{label})
ON EACH [d.body, d.subject];
