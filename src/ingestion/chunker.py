import re

def chunk_document(text: str):

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text.strip()
    )

    return [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]

if __name__ == "__main__":

    from document_loader import load_document

    text = load_document("data/company_policy.txt")

    chunks = chunk_document(text)

    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i + 1}:")
        print(chunk)
