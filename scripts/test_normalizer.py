
from src.ingestion.document_loader import load_document
from src.ingestion.chunker import chunk_document
from src.ingestion.extractor import EntityExtractor
from src.ingestion.normalizer import normalize_extraction
from src.ingestion.extractor import KnowledgeExtraction


def main():
    text = load_document("data/company_policy.txt")
    chunks = chunk_document(text)

    extractor = EntityExtractor()

    all_entities = {}
    all_relationships = []

    for chunk in chunks:
        result = extractor.extract(chunk)

        for entity in result.entities:
            all_entities[entity.name] = entity

        all_relationships.extend(result.relationships)

    raw_extraction = KnowledgeExtraction(
        entities=list(all_entities.values()),
        relationships=all_relationships,
    )

    normalized = normalize_extraction(raw_extraction)

    print("\n========== NORMALIZED ENTITIES ==========")
    for entity in normalized.entities:
        print(entity.model_dump())

    print("\n========== NORMALIZED RELATIONSHIPS ==========")
    for relationship in normalized.relationships:
        print(relationship.model_dump())


if __name__ == "__main__":
    main()
