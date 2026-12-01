from src.vector.embedding import EmbeddingModel
from src.vector.vector_store import VectorStore


class VectorRetriever:

    def __init__(self):

        self.embedding_model = EmbeddingModel()
        self.vector_store = VectorStore()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        document_id: str | None = None,
    ):

        # 1. Convert the user query into an embedding.
        query_embedding = self.embedding_model.embed_text(
            query
        )

        # 2. Search Supabase using cosine similarity.
        results = self.vector_store.similarity_search(
            query_embedding=query_embedding,
            top_k=top_k,
            document_id=document_id,
        )

        return results
