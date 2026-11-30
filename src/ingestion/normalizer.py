
import re
from src.ingestion.extractor import (
    KnowledgeExtraction,
    Entity,
    Relationship,
)

# Map entity variations to canonical names.
ENTITY_ALIASES = {
    "manager approval": "Manager Approval",
    "manager approval requirement": "Manager Approval",

    "standard employees": "Standard Employee",
    "senior administrators": "Senior Administrator",

    "it and security department": "IT and Security",
}

# Entities that we do not need in this initial graph.
IGNORED_ENTITIES = {
    "company access policy",
    "document",
    "access rules",
}


def normalize_name(name: str) -> str:
    """Normalize whitespace and resolve known aliases."""

    cleaned = re.sub(r"\s+", " ", name.strip())
    key = cleaned.casefold()

    return ENTITY_ALIASES.get(key, cleaned)


def normalize_extraction(
    extraction: KnowledgeExtraction,
) -> KnowledgeExtraction:

    # Step 1: Normalize and deduplicate entities.
    entity_map = {}

    for entity in extraction.entities:
        original_name = entity.name
        key = original_name.casefold().strip()

        if key in IGNORED_ENTITIES:
            continue

        canonical_name = normalize_name(original_name)

        normalized_entity = Entity(
            name=canonical_name,
            type=entity.type,
        )

        entity_map[canonical_name] = normalized_entity

    # Step 2: Normalize relationship endpoints.
    normalized_relationships = []

    for relationship in extraction.relationships:

        source = normalize_name(relationship.source)
        target = normalize_name(relationship.target)

        # Discard relationships involving ignored entities.
        if (
            relationship.source.casefold().strip()
            in IGNORED_ENTITIES
            or relationship.target.casefold().strip()
            in IGNORED_ENTITIES
        ):
            continue

        # Discard relationships whose endpoints are missing.
        if source not in entity_map or target not in entity_map:
            continue

        normalized_relationships.append(
            Relationship(
                source=source,
                type=relationship.type,
                target=target,
                evidence=relationship.evidence,
            )
        )

    # Step 3: Deduplicate relationships.
    unique_relationships = {}

    for relationship in normalized_relationships:
        key = (
            relationship.source,
            relationship.type,
            relationship.target,
        )

        unique_relationships[key] = relationship

    return KnowledgeExtraction(
        entities=list(entity_map.values()),
        relationships=list(unique_relationships.values()),
    )
