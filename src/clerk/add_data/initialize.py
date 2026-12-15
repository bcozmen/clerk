def init_db(backend):
    _init_constraints(backend)
    _create_indexes(backend)

def _init_constraints(backend):
    #Person email unique constraint
    backend.execute(
        "constraints.nodes.unique",
        identifiers={
            "name": "person_email_unique",
            "label": "Person",
            "var": "email",
        },
    )

    #Signature content unique constraint
    """backend.execute(
        "constraints.nodes.unique",
        identifiers={
            "name": "signature_content_unique",
            "label": "Signature",
            "var": "content",
        },
    )"""
    #Document file_name unique constraint
    backend.execute(
        "constraints.nodes.unique",
        identifiers={
            "name": "document_file_name_unique",
            "label": "Document",
            "var": "file_name",
        },
    )

    backend.execute(
        "constraints.nodes.unique",
        identifiers={
            "name": "department_name_unique",
            "label": "Department",
            "var": "name",
        },
    )

def _create_indexes(backend):
    #vector index for Document body
    backend.execute(
        "indexes.vector",
        identifiers={
            "index_name": "document_embeddings",
            "label": "Document",
            "var": "embedding",
        },
    )
    #fulltext index (This will depriciate, can only work for document index since parser cannot parse multiple variables)
    backend.execute(
        "indexes.fulltext",
        identifiers={
            "index_name": "document_fulltext",
            "label": "Document",
        },
    )