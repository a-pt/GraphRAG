
from pathlib import Path

def load_document(file_path: str) -> str:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(file_path)

    return path.read_text(encoding="utf-8")


if __name__ == "__main__":
    text = load_document("data/company_policy.txt")
    print(text)
