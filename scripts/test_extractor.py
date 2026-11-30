from src.ingestion.document_loader import load_document
from src.ingestion.chunker import chunk_document
from src.ingestion.extractor import EntityExtractor


def main():

    text = load_document(
        "data/company_policy.txt"
    )

    chunks = chunk_document(text)

    extractor = EntityExtractor()

    all_entities = {}
    all_relationships = []

    for i, chunk in enumerate(chunks):

        print(f"\nProcessing chunk {i + 1}")

        result = extractor.extract(chunk)

        for entity in result.entities:
            all_entities[entity.name] = entity

        all_relationships.extend(
            result.relationships
        )

    print("\n========== ENTITIES ==========")

    for entity in all_entities.values():
        print(entity.model_dump())

    print("\n========== RELATIONSHIPS ==========")

    for relationship in all_relationships:
        print(relationship.model_dump())


if __name__ == "__main__":
    main()
