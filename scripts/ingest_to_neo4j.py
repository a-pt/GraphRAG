
from src.ingestion.document_loader import load_document
from src.ingestion.chunker import chunk_document
from src.ingestion.extractor import (
    EntityExtractor,
    KnowledgeExtraction,
)
from src.ingestion.normalizer import normalize_extraction
from src.ingestion.relationship_validator import validate_relationships
from src.graph.neo4j_store import Neo4jStore


def main():

    # Step 1: Load and chunk the document.
    document = load_document("data/company_policy.txt")
    chunks = chunk_document(document)

    print("Total chunks:", len(chunks))

    # Step 2: Extract entities and relationships.
    extractor = EntityExtractor()

    all_entities = {}
    all_relationships = []

    for index, chunk in enumerate(chunks):

        print(f"Extracting chunk {index + 1}/{len(chunks)}")

        extraction = extractor.extract(chunk)

        for entity in extraction.entities:
            all_entities[entity.name] = entity

        all_relationships.extend(extraction.relationships)

    raw_extraction = KnowledgeExtraction(
        entities=list(all_entities.values()),
        relationships=all_relationships,
    )

    # Step 3: Normalize entities and relationships.
    normalized = normalize_extraction(raw_extraction)

    # Step 4: Validate relationships.
    validation = validate_relationships(
        normalized,
        document,
    )

    print("\nValidation summary")
    print("Accepted:", len(validation.accepted))
    print("Review:", len(validation.review))
    print("Rejected:", len(validation.rejected))

    # Step 5: Persist knowledge in Neo4j.
    store = Neo4jStore()

    try:
        store.initialize_schema()

        summary = store.ingest(
            document_id="DOC001",
            document_title="COMPANY ACCESS POLICY",
            version="2.0",
            chunks=chunks,
            entities=normalized.entities,
            accepted=validation.accepted,
            review=validation.review,
        )

        print("\n========== NEO4J INGESTION ==========")

        for key, value in summary.items():
            print(f"{key}: {value}")

    finally:
        store.close()


if __name__ == "__main__":
    main()
