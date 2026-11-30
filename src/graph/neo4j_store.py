
import os
import hashlib
import json

from datetime import datetime, timezone

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()


def make_id(value: str) -> str:
    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


def normalize_text(text: str) -> str:
    return " ".join(text.split()).casefold()


class Neo4jStore:

    def __init__(self):

        self.driver = GraphDatabase.driver(
            os.environ["NEO4J_URI"],
            auth=(
                os.environ["NEO4J_USERNAME"],
                os.environ["NEO4J_PASSWORD"],
            ),
        )

        self.driver.verify_connectivity()

    def close(self):
        self.driver.close()

    def initialize_schema(self):

        queries = [
            """
            CREATE CONSTRAINT entity_id IF NOT EXISTS
            FOR (e:Entity)
            REQUIRE e.id IS UNIQUE
            """,
            """
            CREATE CONSTRAINT document_id IF NOT EXISTS
            FOR (d:Document)
            REQUIRE d.id IS UNIQUE
            """,
            """
            CREATE CONSTRAINT chunk_id IF NOT EXISTS
            FOR (c:Chunk)
            REQUIRE c.id IS UNIQUE
            """,
            """
            CREATE CONSTRAINT fact_id IF NOT EXISTS
            FOR (f:Fact)
            REQUIRE f.id IS UNIQUE
            """,
        ]

        with self.driver.session() as session:
            for query in queries:
                session.run(query).consume()

    def _find_chunk_id(
        self,
        evidence,
        chunks,
        document_version_id,
    ):

        evidence = normalize_text(evidence)

        for index, chunk in enumerate(chunks):

            if evidence in normalize_text(chunk):
                return (
                    f"{document_version_id}:chunk:{index}"
                )

        return None

    def ingest(
        self,
        document_id,
        document_title,
        version,
        chunks,
        entities,
        accepted,
        review,
    ):

        now = datetime.now(timezone.utc).isoformat()

        document_version_id = f"{document_id}:{version}"

        # 1. Document version.
        document_data = {
            "id": document_version_id,
            "document_id": document_id,
            "title": document_title,
            "version": version,
            "ingested_at": now,
            "is_current": True,
        }

        # 2. Chunks.
        chunk_data = []

        for index, content in enumerate(chunks):

            chunk_data.append({
                "id": f"{document_version_id}:chunk:{index}",
                "document_id": document_version_id,
                "chunk_index": index,
                "content": content,
            })

        # 3. Entities.
        entity_data = []

        entity_types = {}

        for entity in entities:

            entity_id = make_id(
                f"{entity.type}:{entity.name.casefold()}"
            )

            entity_types[entity.name] = entity.type

            entity_data.append({
                "id": entity_id,
                "name": entity.name,
                "type": entity.type,
            })

        # 4. Facts.
        fact_data = []

        facts_with_status = (
            [(fact, "ACCEPTED") for fact in accepted]
            + [(fact, "REVIEW") for fact in review]
        )

        for fact, status in facts_with_status:

            fact_identity = json.dumps(
                [
                    document_version_id,
                    fact.source,
                    fact.type,
                    fact.target,
                    fact.evidence,
                ],
                ensure_ascii=False,
            )

            fact_id = make_id(fact_identity)

            source_id = make_id(
                f"{entity_types[fact.source]}:"
                f"{fact.source.casefold()}"
            )

            target_id = make_id(
                f"{entity_types[fact.target]}:"
                f"{fact.target.casefold()}"
            )

            chunk_id = self._find_chunk_id(
                fact.evidence,
                chunks,
                document_version_id,
            )

            fact_data.append({
                "id": fact_id,
                "source_id": source_id,
                "target_id": target_id,
                "document_id": document_version_id,
                "document_version": version,
                "chunk_id": chunk_id,
                "predicate": fact.type,
                "evidence": fact.evidence,
                "status": status,
                "lifecycle": (
                    "ACTIVE"
                    if status == "ACCEPTED"
                    else "PENDING_REVIEW"
                ),
                "ingested_at": now,
            })

        incoming_fact_ids = [
            fact["id"] for fact in fact_data
        ]

        # 5. Persist everything atomically.
        with self.driver.session() as session:

            session.execute_write(
                self._write_graph,
                document_data,
                chunk_data,
                entity_data,
                fact_data,
                incoming_fact_ids,
            )

        return {
            "documents": 1,
            "chunks": len(chunk_data),
            "entities": len(entity_data),
            "accepted_facts": len(accepted),
            "review_facts": len(review),
        }

    @staticmethod
    def _write_graph(
        tx,
        document_data,
        chunk_data,
        entity_data,
        fact_data,
        incoming_fact_ids,
    ):

        # A. Mark previous versions as non-current.
        tx.run(
            """
            MATCH (d:Document {
                document_id: $document_id
            })
            SET d.is_current = false
            """,
            document_id=document_data["document_id"],
        ).consume()

        # B. Create/update the current document version.
        tx.run(
            """
            MERGE (d:Document {id: $id})
            SET d.document_id = $document_id,
                d.title = $title,
                d.version = $version,
                d.ingested_at = $ingested_at,
                d.is_current = true
            """,
            **document_data,
        ).consume()

        # C. Supersede old facts not present in this ingestion.
        tx.run(
            """
            MATCH (f:Fact)-[:SUPPORTED_BY_DOCUMENT]->
                  (d:Document {
                      document_id: $document_id
                  })

            WHERE NOT f.id IN $incoming_fact_ids

            AND coalesce(f.lifecycle, "ACTIVE") <> "SUPERSEDED"

            SET f.lifecycle = "SUPERSEDED",
                f.valid_until = $ingested_at,
                f.updated_at = $ingested_at
            """,
            document_id=document_data["document_id"],
            incoming_fact_ids=incoming_fact_ids,
            ingested_at=document_data["ingested_at"],
        ).consume()

        # D. Create/update chunks.
        tx.run(
            """
            UNWIND $chunks AS row

            MATCH (d:Document {id: row.document_id})

            MERGE (c:Chunk {id: row.id})

            SET c.content = row.content,
                c.chunk_index = row.chunk_index

            MERGE (d)-[:HAS_CHUNK]->(c)
            """,
            chunks=chunk_data,
        ).consume()

        # E. Create/update entities.
        tx.run(
            """
            UNWIND $entities AS row

            MERGE (e:Entity {id: row.id})

            SET e.name = row.name,
                e.type = row.type
            """,
            entities=entity_data,
        ).consume()

        # F. Create/update facts.
        tx.run(
            """
            UNWIND $facts AS row

            MATCH (s:Entity {id: row.source_id})
            MATCH (t:Entity {id: row.target_id})
            MATCH (d:Document {id: row.document_id})

            MERGE (f:Fact {id: row.id})

            ON CREATE SET
                f.created_at = row.ingested_at,
                f.valid_from = row.ingested_at

            SET f.predicate = row.predicate,
                f.evidence = row.evidence,
                f.status = row.status,
                f.lifecycle = row.lifecycle,
                f.document_version = row.document_version,
                f.source_document_id = row.document_id,
                f.chunk_id = row.chunk_id,
                f.updated_at = row.ingested_at,
                f.valid_until = null

            MERGE (s)-[:SUBJECT_OF]->(f)
            MERGE (f)-[:OBJECT_IS]->(t)
            MERGE (f)-[:SUPPORTED_BY_DOCUMENT]->(d)
            """,
            facts=fact_data,
        ).consume()

        # G. Link facts to supporting chunks.
        tx.run(
            """
            UNWIND $facts AS row

            WITH row
            WHERE row.chunk_id IS NOT NULL

            MATCH (f:Fact {id: row.id})
            MATCH (c:Chunk {id: row.chunk_id})

            MERGE (f)-[:SUPPORTED_BY_CHUNK]->(c)
            """,
            facts=fact_data,
        ).consume()
