import os

import psycopg

from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from dotenv import load_dotenv

load_dotenv()


class VectorStore:

    def __init__(self):

        self.database_url = os.environ["POSTGRES_URL"]

    def _connect(self):

        conn = psycopg.connect(
            self.database_url,
            row_factory=dict_row,
        )

        register_vector(conn)

        return conn

    def upsert_document_chunks(
        self,
        document_id: str,
        document_version: str,
        chunks: list[str],
        embeddings: list[list[float]],
    ):

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Number of chunks and embeddings must match"
            )

        rows = []

        for index, (chunk, embedding) in enumerate(
            zip(chunks, embeddings)
        ):

            if len(embedding) != 384:
                raise ValueError(
                    f"Expected 384 dimensions, got {len(embedding)}"
                )

            chunk_id = (
                f"{document_id}:{document_version}:chunk:{index}"
            )

            metadata = {
                "chunk_index": index,
                "source": document_id,
            }

            rows.append((
                chunk_id,
                document_id,
                document_version,
                index,
                chunk,
                Vector(embedding),
                psycopg.types.json.Jsonb(metadata),
            ))

        with self._connect() as conn:

            # Mark previous versions and old chunks inactive.
            conn.execute(
                """
                UPDATE document_chunks
                SET is_current = FALSE
                WHERE document_id = %s
                """,
                (document_id,),
            )

            # Insert or update the current version.
            with conn.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO document_chunks (
                        id,
                        document_id,
                        document_version,
                        chunk_index,
                        content,
                        embedding,
                        metadata,
                        is_current
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE)

                    ON CONFLICT (id)
                    DO UPDATE SET
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding,
                        metadata = EXCLUDED.metadata,
                        is_current = TRUE
                    """,
                    rows,
                )
        return len(rows)

    def similarity_search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        document_id: str | None = None,
    ):

        if len(query_embedding) != 384:
            raise ValueError(
                "Query embedding must have 384 dimensions"
            )

        query_vector = Vector(query_embedding)

        sql = """
            SELECT
                id,
                document_id,
                document_version,
                chunk_index,
                content,
                metadata,
                1 - (embedding <=> %s) AS similarity

            FROM document_chunks

            WHERE is_current = TRUE
        """

        params = [query_vector]

        if document_id is not None:
            sql += " AND document_id = %s"
            params.append(document_id)

        sql += """
            ORDER BY embedding <=> %s
            LIMIT %s
        """

        params.extend([query_vector, top_k])

        with self._connect() as conn:

            rows = conn.execute(
                sql,
                params,
            ).fetchall()

        return rows
