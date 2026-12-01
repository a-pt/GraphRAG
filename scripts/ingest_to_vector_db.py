from src.ingestion.document_loader import load_document
from src.ingestion.chunker import chunk_document

from src.vector.embedding import EmbeddingModel
from src.vector.vector_store import VectorStore


def main():

    document_id = "DOC001"

    # Use the version that is currently authoritative.
    document_version = "2.0"

    # 1. Load document.
    document = load_document(
        "data/company_policy.txt"
    )

    # 2. Split document into chunks.
    chunks = chunk_document(document)

    print("Total chunks:", len(chunks))

    # 3. Generate embeddings.
    embedding_model = EmbeddingModel()

    embeddings = embedding_model.embed_texts(chunks)

    print("Generated embeddings:", len(embeddings))
    print("Embedding dimension:", len(embeddings[0]))

    # 4. Store embeddings in Supabase.
    vector_store = VectorStore()

    count = vector_store.upsert_document_chunks(
        document_id=document_id,
        document_version=document_version,
        chunks=chunks,
        embeddings=embeddings,
    )

    print("\nVector ingestion completed.")
    print("Stored chunks:", count)


if __name__ == "__main__":
    main()
