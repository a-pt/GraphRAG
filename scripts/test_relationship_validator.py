
from src.ingestion.document_loader import load_document
from src.ingestion.chunker import chunk_document
from src.ingestion.extractor import (
    EntityExtractor,
    KnowledgeExtraction,
)
from src.ingestion.normalizer import normalize_extraction
from src.ingestion.relationship_validator import validate_relationships


def main():

    document = load_document("data/company_policy.txt")
    chunks = chunk_document(document)

    extractor = EntityExtractor()

    all_entities = {}
    all_relationships = []

    for chunk in chunks:
        extraction = extractor.extract(chunk)

        for entity in extraction.entities:
            all_entities[entity.name] = entity

        all_relationships.extend(extraction.relationships)

    raw_extraction = KnowledgeExtraction(
        entities=list(all_entities.values()),
        relationships=all_relationships,
    )

    normalized = normalize_extraction(raw_extraction)

    validation = validate_relationships(
        normalized,
        document,
    )

    print("\n========== ACCEPTED ==========")

    for rel in validation.accepted:
        print(rel.model_dump())

    print("\n========== NEEDS REVIEW ==========")

    for rel in validation.review:
        print(rel.model_dump())
        print("Reason:", validation.reasons[
            f"{rel.source} --{rel.type}--> {rel.target}"
        ])

    print("\n========== REJECTED ==========")

    for rel in validation.rejected:
        print(rel.model_dump())
        print("Reason:", validation.reasons[
            f"{rel.source} --{rel.type}--> {rel.target}"
        ])

    print("\n========== SUMMARY ==========")
    print("Accepted:", len(validation.accepted))
    print("Needs review:", len(validation.review))
    print("Rejected:", len(validation.rejected))


if __name__ == "__main__":
    main()
