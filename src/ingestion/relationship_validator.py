
import re
from pydantic import BaseModel

from src.ingestion.extractor import (
    Entity,
    Relationship,
    KnowledgeExtraction,
)


# Known relationship constraints for our company policy.
# These are domain-specific rules, not universal graph rules.

ALLOWED_RELATIONSHIP_PAIRS = {
    (
        "Engineering",
        "AUTHORIZED_TO_USE",
        "Analytics Platform",
    ),

    (
        "Analytics Platform",
        "GOVERNED_BY",
        "Analytics Access Policy",
    ),

    (
        "Analytics Access Policy",
        "APPLIES_TO",
        "Engineering",
    ),

    (
        "Standard Employee",
        "REQUIRES",
        "Manager Approval",
    ),

    (
        "Senior Administrator",
        "EXEMPT_FROM",
        "Manager Approval",
    ),

    (
        "Senior Administrator",
        "AUTHORIZED_TO_USE",
        "Analytics Platform",
    ),

    (
        "IT and Security",
        "MAINTAINS",
        "Analytics Access Policy",
    ),
}


# Valid source and target entity types for each relationship.
ALLOWED_COMBINATIONS = {
    "AUTHORIZED_TO_USE": {
        ("Department", "Product"),
        ("Role", "Product"),
    },
    "GOVERNED_BY": {
        ("Product", "Policy"),
    },
    "APPLIES_TO": {
        ("Policy", "Department"),
    },
    "REQUIRES": {
        ("Role", "Policy"),
    },
    "EXEMPT_FROM": {
        ("Role", "Policy"),
    },
    "MAINTAINS": {
        ("Department", "Policy"),
    },
    "BELONGS_TO": {
        ("Employee", "Department"),
    },
}


class ValidationResult(BaseModel):
    accepted: list[Relationship] = []
    review: list[Relationship] = []
    rejected: list[Relationship] = []

    reasons: dict[str, str] = {}


def normalize_text(text: str) -> str:
    """Normalize whitespace for evidence matching."""
    return re.sub(r"\s+", " ", text).strip().casefold()


def relationship_key(rel: Relationship) -> str:
    return f"{rel.source} --{rel.type}--> {rel.target}"


def validate_relationships(
    extraction: KnowledgeExtraction,
    original_document: str,
) -> ValidationResult:

    result = ValidationResult()

    entity_types = {
        entity.name: entity.type
        for entity in extraction.entities
    }

    document_text = normalize_text(original_document)

    for rel in extraction.relationships:

        key = relationship_key(rel)

        # 1. Check whether both entities exist.
        if rel.source not in entity_types:
            result.rejected.append(rel)
            result.reasons[key] = "Source entity does not exist."
            continue

        if rel.target not in entity_types:
            result.rejected.append(rel)
            result.reasons[key] = "Target entity does not exist."
            continue

        # 2. Check whether the evidence appears in the document.
        evidence = normalize_text(rel.evidence)

        if not evidence or evidence not in document_text:
            result.rejected.append(rel)
            result.reasons[key] = (
                "Supporting evidence was not found in the document."
            )
            continue

        # 3. Check the relationship type.
        allowed = ALLOWED_COMBINATIONS.get(rel.type)

        if allowed is None:
            result.rejected.append(rel)
            result.reasons[key] = "Unknown relationship type."
            continue

        source_type = entity_types[rel.source]
        target_type = entity_types[rel.target]

        combination = (source_type, target_type)

        # 4. Schema mismatch means manual review.
        if combination not in allowed:

            result.review.append(rel)
            result.reasons[key] = (
                f"Entity type combination {combination} "
                f"is not allowed for {rel.type}."
            )
            continue

        # 5. Check the actual relationship pair.
        relationship_signature = (
            rel.source,
            rel.type,
            rel.target,
        )

        if relationship_signature not in ALLOWED_RELATIONSHIP_PAIRS:
            result.review.append(rel)
            result.reasons[key] = (
                "Relationship is not present in the approved "
                "relationship rules. Requires semantic review."
            )
            continue

        # 6. Structurally valid and explicitly allowed.
        result.accepted.append(rel)

    return result
