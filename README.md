# Clerk

Clerk is Basidex’s document-ingestion and database-building component. It turns a collection of source documents into the initial structured knowledge base used by Librarian.

## Architecture

Clerk processes documents through a small ingestion and enrichment pipeline:

1. **Parse source files.** `DocumentParser` reads plain-text email and calendar documents and separates document content from available metadata.
2. **Build the graph.** `DataAdder` writes documents and extracted entities to Neo4j, then connects them with relationships. This gives the database a basic representation of both the content and the people or organizational information associated with it.
3. **Enrich and index.** Additional processing can consolidate and parse signature information, add organizational data, and create document embeddings. Neo4j stores the graph and provides the full-text and vector indexes used for retrieval.

At a high level, the data flow is:

```text
Source documents → parse and structure → enrich and embed → Neo4j graph database
```

## Main components

- `src/clerk/parser/` — document parsing and metadata extraction.
- `src/clerk/model/` — structured models for documents, people, and extracted information.
- `src/clerk/add_data/` — Neo4j initialization, document ingestion, graph updates, and enrichment operations.
- `src/clerk/queries/` — Cypher queries and prompts used by ingestion and enrichment.

## Ingestion workflow

The main workflow is orchestrated through `DataAdder`. Database initialization is optional; enable it when setting up the initial database. After ingestion, run the enrichment and embedding operations needed for the dataset and downstream search.

```python
from clerk.add_data import DataAdder

adder = DataAdder(
    init_db_flag=True,
    data_source="/path/to/documents",
    query_source="/path/to/clerk/src/clerk/queries",
)

adder.add()
adder.merge_signatures()
adder.create_embeddings()
```

The `data_source` directory should contain the plain-text source files supported by the parser. `query_source` should point to Clerk’s query directory. `DataAdder` connects to Neo4j using `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, and `NEO4J_DATABASE`. Embedding and language-model-backed enrichment also require the corresponding services to be available in the configured development environment.

Clerk is currently maintained as a source-tree project rather than a standalone packaged application; its data paths and some service settings are workspace-specific.
