CREATE CONSTRAINT {name} IF NOT EXISTS
FOR (p:{label})
REQUIRE (p.{var1}, p.{var2}) IS UNIQUE;
