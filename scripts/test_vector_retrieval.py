from src.vector.vector_retriever import VectorRetriever


def main():

    retriever = VectorRetriever()

    queries = [
        "Can a senior administrator access the analytics system without approval?",

        "Which department is allowed to use the analytics platform?",

        "Who maintains the analytics access policy?",

        "Do standard employees need permission from their manager?",
    ]

    for query in queries:

        print("\n" + "=" * 70)
        print("QUESTION:", query)
        print("=" * 70)

        results = retriever.retrieve(
            query=query,
            top_k=5,
            document_id="DOC001",
        )

        for index, result in enumerate(results):

            print(f"\nResult {index + 1}")

            print("Chunk:", result["chunk_index"])

            print(
                "Similarity:",
                round(float(result["similarity"]), 4),
            )

            print("Content:", result["content"])


if __name__ == "__main__":
    main()
