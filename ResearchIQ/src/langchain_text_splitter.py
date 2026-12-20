
from document_loader import load_research_papers
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_research_documents():

    # Step 1: Load PDF documents
    documents = load_research_papers()

    # Step 2: Create text splitter
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    # Step 3: Split documents into chunks
    chunks = text_splitter.split_documents(documents)

    print("\nText splitting completed!")
    print("Total pages:", len(documents))
    print("Total chunks:", len(chunks))

    # Step 4: Display first chunk
    if chunks:
        print("\nFirst chunk preview:\n")
        print(chunks[0].page_content[:500])

        print("\nFirst chunk metadata:")
        print(chunks[0].metadata)

    return chunks


if __name__ == "__main__":
    split_research_documents()
