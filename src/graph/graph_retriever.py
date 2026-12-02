
import os

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()


class GraphRetriever:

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

    @staticmethod
    def _retrieve(tx, query, limit, document_id,preferred_predicates,):

        cypher = """
        // Step 1: Find entities explicitly mentioned in the question.
        MATCH (seed:Entity)
        WHERE toLower($search_text) CONTAINS toLower(seed.name)

        // Step 2: Traverse one-hop or two-hop graph paths.
        MATCH p = (seed)-[:SUBJECT_OF|OBJECT_IS*2..4]-(other:Entity)

        // Step 3: Every fact in the path must be accepted and active.
        WHERE all(
            n IN nodes(p)
            WHERE NOT n:Fact OR (
                n.status = 'ACCEPTED'
                AND coalesce(n.lifecycle, 'ACTIVE') = 'ACTIVE'
            )
        )

        // Step 4: Extract the facts from each path.
        WITH seed, p
        UNWIND [n IN nodes(p) WHERE n:Fact] AS f

        // Recover the subject and object of each fact.
        MATCH (s:Entity)-[:SUBJECT_OF]->(f)-[:OBJECT_IS]->(t:Entity)

        // Step 5: Retrieve document and chunk provenance.
        MATCH (f)-[:SUPPORTED_BY_DOCUMENT]->(d:Document)
        MATCH (f)-[:SUPPORTED_BY_CHUNK]->(c:Chunk)

        WHERE coalesce(d.is_current, true) = true
          AND ($document_id IS NULL OR d.document_id = $document_id)

        // Step 6: Calculate lexical relevance.
        WITH seed, p, f, s, t, d, c,

        CASE
            WHEN f.predicate = head($preferred_predicates)
                THEN 12

            WHEN f.predicate IN $preferred_predicates
                THEN 10

            ELSE 0
        END AS intent_score,

        reduce(
            score = 0,
            term IN split(toLower($search_text), ' ')
            |
            score +
            CASE
                WHEN size(term) <= 2 THEN 0
                WHEN term IN [
                    'who', 'which', 'what', 'where', 'when',
                    'does', 'do', 'can', 'the', 'is', 'a',
                    'an', 'to', 'of', 'by', 'from', 'with',
                    'without', 'and', 'are', 'be', 'use',
                    'used', 'allowed'
                ] THEN 0
                WHEN toLower(f.predicate) CONTAINS term THEN 3
                WHEN toLower(f.evidence) CONTAINS term THEN 1
                ELSE 0
            END
        ) AS lexical_score

        // Step 7: Aggregate duplicate paths for each fact.
        WITH
            f, s, t, d, c,
            max(intent_score) AS fact_intent_score,
            max(lexical_score) AS fact_lexical_score,
            min(size([n IN nodes(p) WHERE n:Fact])) AS distance,
            count(DISTINCT seed) AS seed_matches

        // Step 8: Aggregate facts by source chunk.
        WITH
            c, d,
            collect(DISTINCT {
                source: s.name,
                predicate: f.predicate,
                target: t.name,
                evidence: f.evidence,
                status: f.status
            }) AS facts,
            sum(fact_intent_score) AS intent_score,
            sum(fact_lexical_score) AS lexical_score,
            sum(seed_matches) AS matched_entities,
            count(DISTINCT f) AS fact_count,
            min(distance) AS min_distance

        // Step 9: Return the most relevant chunks first.
        RETURN
            c.id AS chunk_id,
            c.content AS content,
            c.chunk_index AS chunk_index,
            d.document_id AS document_id,
            d.version AS document_version,
            facts,
            intent_score,
            lexical_score,
            matched_entities,
            fact_count,
            min_distance

        ORDER BY
            intent_score DESC,
            lexical_score DESC,
            matched_entities DESC,
            fact_count DESC,
            min_distance ASC

        LIMIT $limit
        """

        result = tx.run(
            cypher,
            search_text=query,
            limit=limit,
            document_id=document_id,
            preferred_predicates=preferred_predicates,
        )

        return [record.data() for record in result]

    def retrieve(
        self,
        query: str,
        limit: int = 5,
        document_id: str | None = None,
        preferred_predicates: list[str] | None = None,
    ):

        if preferred_predicates is None:
            preferred_predicates = []

        with self.driver.session() as session:
            return session.execute_read(
                self._retrieve,
                query,
                limit,
                document_id,
                preferred_predicates,
            )
