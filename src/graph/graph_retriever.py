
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
    def _retrieve(tx, query, limit, document_id):

        cypher = """
        MATCH (e:Entity)

        WHERE toLower($query) CONTAINS toLower(e.name)

        MATCH (s:Entity)-[:SUBJECT_OF]->(f:Fact)
              -[:OBJECT_IS]->(t:Entity)

        WHERE s.id = e.id OR t.id = e.id 

        MATCH (f)-[:SUPPORTED_BY_DOCUMENT]->(d:Document)

        MATCH (f)-[:SUPPORTED_BY_CHUNK]->(c:Chunk)

        WHERE f.status = 'ACCEPTED'
          AND coalesce(f.lifecycle, 'ACTIVE') = 'ACTIVE'
          AND coalesce(d.is_current, true) = true
          AND ($document_id IS NULL OR d.document_id = $document_id)

        WITH
            c,
            d,
            collect(DISTINCT {
                source: s.name,
                predicate: f.predicate,
                target: t.name,
                evidence: f.evidence,
                status: f.status
            }) AS facts

        RETURN
            c.id AS chunk_id,
            c.content AS content,
            c.chunk_index AS chunk_index,
            d.document_id AS document_id,
            d.version AS document_version,
            facts

        ORDER BY c.chunk_index

        LIMIT $limit
        """

        result = tx.run(
            cypher,
            query=query,
            limit=limit,
        )

        return [record.data() for record in result]

    def retrieve(
        self,
        query: str,
        limit: int = 5,
        document_id: str | None = None,
    ):
        with self.driver.session() as session:
            return session.execute_read(
                self._retrieve,
                query,
                limit,
                document_id,
            )
