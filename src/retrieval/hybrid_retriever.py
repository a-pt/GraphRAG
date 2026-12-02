
from src.vector.vector_retriever import VectorRetriever
from src.graph.graph_retriever import GraphRetriever
from src.retrieval.query_intent import classify_query

class HybridRetriever:

    def __init__(self):

        self.vector_retriever = VectorRetriever()
        self.graph_retriever = GraphRetriever()

    def close(self):
        self.graph_retriever.close()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        document_id: str | None = None,
        rrf_k: int = 60,
    ):

        # 1. Retrieve from Supabase.
        vector_results = self.vector_retriever.retrieve(
            query=query,
            top_k=top_k,
            document_id=document_id,
        )

        intent_info = classify_query(query)
        # 2. Retrieve from Neo4j.
        graph_results = self.graph_retriever.retrieve(
            query=query,
            limit=top_k,
            document_id=document_id,
            preferred_predicates=intent_info["preferred_predicates"],
        )

        # 3. Create a common result collection.
        fused = {}

        def get_item(chunk_id):

            if chunk_id not in fused:
                fused[chunk_id] = {
                    "chunk_id": chunk_id,
                    "content": None,
                    "document_id": None,
                    "document_version": None,
                    "chunk_index": None,
                    "similarity": None,
                    "graph_lexical_score": None,
                    "graph_matched_entities": None,
                    "graph_fact_count": None,
                    "graph_distance": None,
                    "rrf_score": 0.0,
                    "retrieval_sources": [],
                    "facts": [],
                    "query_intent": intent_info["intent"],
                    "graph_intent_score": None,
                }

            return fused[chunk_id]

        # 4. Add vector search rankings.
        for rank, row in enumerate(vector_results, start=1):

            chunk_id = row["id"]

            item = get_item(chunk_id)

            item["content"] = row["content"]
            item["document_id"] = row["document_id"]
            item["document_version"] = row["document_version"]
            item["chunk_index"] = row["chunk_index"]
            item["similarity"] = float(row["similarity"])

            item["rrf_score"] += 1 / (rrf_k + rank)

            item["retrieval_sources"].append("VECTOR")

        # 5. Add graph search rankings.
        for rank, row in enumerate(graph_results, start=1):

            chunk_id = row["chunk_id"]

            item = get_item(chunk_id)

            item["content"] = row["content"]
            item["document_id"] = row["document_id"]
            item["document_version"] = row["document_version"]
            item["chunk_index"] = row["chunk_index"]

            item["rrf_score"] += 1 / (rrf_k + rank)

            item["retrieval_sources"].append("GRAPH")

            item["facts"].extend(row["facts"])
            item["graph_lexical_score"] = row["lexical_score"]
            item["graph_matched_entities"] = row["matched_entities"]
            item["graph_fact_count"] = row["fact_count"]
            item["graph_distance"] = row["min_distance"]
            item["graph_intent_score"] = row["intent_score"]

        # 6. Deduplicate retrieval sources and facts.
        for item in fused.values():

            item["retrieval_sources"] = list(
                dict.fromkeys(item["retrieval_sources"])
            )

            unique_facts = {}

            for fact in item["facts"]:

                key = (
                    fact["source"],
                    fact["predicate"],
                    fact["target"],
                )

                unique_facts[key] = fact

            item["facts"] = list(unique_facts.values())

        # 7. Rank the combined results.
        results = sorted(
            fused.values(),
            key=lambda item: item["rrf_score"],
            reverse=True,
        )

        for item in results:

            graph_intent_score = item.get("graph_intent_score") or 0

            item["final_score"] = (
                item["rrf_score"]
                + 0.001 * graph_intent_score
            )

        results = sorted(
            results,
            key=lambda item: item["final_score"],
            reverse=True
        )

        return results[:top_k]

