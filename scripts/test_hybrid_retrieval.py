
from src.retrieval.hybrid_retriever import HybridRetriever


def main():

    retriever = HybridRetriever()

    questions = [
        "Can a senior administrator access the analytics system without approval?",

        "Which department is allowed to use the analytics platform?",

        "Who maintains the analytics access policy?",

        "Do standard employees need permission from their manager?",
    ]

    try:

        for query in questions:

            print("\n" + "=" * 80)
            print("QUESTION:", query)
            print("=" * 80)

            results = retriever.retrieve(
                query=query,
                top_k=5,
                document_id="DOC001",
            )

            for rank, result in enumerate(results, start=1):

                print(f"\nRESULT {rank}")

                print("Chunk ID:", result["chunk_id"])

                print("Chunk index:", result["chunk_index"])

                print(
                    "Retrieval sources:",
                    result["retrieval_sources"],
                )

                print(
                    "Vector similarity:",
                    result["similarity"],
                )

                print(
                    "RRF score:",
                    round(result["rrf_score"], 5),
                )

                print("\nContent:")
                print(result["content"])

                if result["facts"]:

                    print("\nAccepted graph facts:")

                    for fact in result["facts"]:

                        print(
                            f'{fact["source"]} '
                            f'--{fact["predicate"]}--> '
                            f'{fact["target"]}'
                        )
                print("\nGraph ranking diagnostics:")
                print("Lexical score:", result["graph_lexical_score"])
                print("Matched entities:", result["graph_matched_entities"])
                print("Accepted fact count:", result["graph_fact_count"])
                print("Graph distance:", result["graph_distance"])
                print("Query intent:", result["query_intent"])
                print("Graph intent score:", result["graph_intent_score"])
                print("Final ranking score:", round(result["final_score"], 5))

    finally:
        retriever.close()


if __name__ == "__main__":
    main()
