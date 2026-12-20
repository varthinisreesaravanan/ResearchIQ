
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader

# Project folder
PROJECT_FOLDER = Path(__file__).resolve().parent.parent

# PDF folder
PDF_FOLDER = PROJECT_FOLDER / "uploaded_papers"


def load_research_papers():

    documents = []

    pdf_files = list(PDF_FOLDER.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            "No PDF files found in uploaded_papers folder."
        )

    for pdf_file in pdf_files:

        print(f"Loading: {pdf_file.name}")

        loader = PyPDFLoader(str(pdf_file))

        pages = loader.load()

        documents.extend(pages)

        print(f"Pages loaded: {len(pages)}")

    print("\nTotal pages loaded:", len(documents))

    return documents


if __name__ == "__main__":

    loaded_documents = load_research_papers()

    print("\nFirst page preview:\n")

    print(loaded_documents[0].page_content[:500])

    print("\nPage metadata:")
    print(loaded_documents[0].metadata)
