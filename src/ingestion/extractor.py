from pydantic import BaseModel, Field
from typing import Literal


class Entity(BaseModel):
    name: str
    type: Literal[
        "Department",
        "Product",
        "Role",
        "Policy"
    ]


class Relationship(BaseModel):
    source: str
    type: Literal[
        "CAN_ACCESS",
        "USES",
        "EXEMPT_FROM",
        "REQUIRES"
    ]
    target: str


class KnowledgeExtraction(BaseModel):
    entities: list[Entity] = Field(default_factory=list)
    relationships: list[Relationship] = Field(default_factory=list)
