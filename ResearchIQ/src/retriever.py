
from vector_database import create_vector_database


def get_retriever():

    # Step 1: Create vector database
    vector_store = create_vector_database()

    # Step 2: Create retriever
    retriever = vector_store.as_retriever(
        search_kwargs={"k": 5}
    )

    print("Retriever created successfully!")
    print("Top relevant chunks: 5")

    return retriever


if __name__ == "__main__":

    retriever = get_retriever()

    query = "What is Retrieval Augmented Generation?"

    results = retriever.invoke(query)

    print("\nRetrieved Research Paper Information:\n")

    for index, document in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("Source:", document.metadata.get("source"))
        print("Page:", document.metadata.get("page"))
        print("Content:", document.page_content[:300])
        print("-" * 50)
