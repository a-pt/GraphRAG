from src.graph.graph_retriever import GraphRetriever
from src.vector.vector_retriever import VectorRetriever
from src.ingestion.extractor import EntityExtractor


def retrieve_context(question):

    # 1. Retrieve relevant document chunks
    vector_results = vector_retriever.search(
        question,
        top_k=5
    )

    # 2. Extract entities from the question
    entities = entity_extractor.extract(question)

    # 3. Retrieve connected graph information
    graph_results = graph_retriever.search(entities)

    # 4. Combine the results
    context = {
        "documents": vector_results,
        "relationships": graph_results
    }

    return context


def answer_question(question):

    context = retrieve_context(question)

    response = llm.generate(
        question=question,
        context=context
    )

    return response
