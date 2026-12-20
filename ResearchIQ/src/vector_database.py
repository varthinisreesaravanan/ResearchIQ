
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import joblib
import uuid

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
MODEL_FOLDER = PROJECT_FOLDER / "models"

load_dotenv(PROJECT_FOLDER / ".env")

CACHE_FILE = MODEL_FOLDER / "gemini_embeddings.pkl"


def create_vector_database():

    # Step 1: Load saved embeddings
    saved_data = joblib.load(CACHE_FILE)

    chunks = saved_data["chunks"]
    vectors = saved_data["vectors"]

    print("Total chunks:", len(chunks))
    print("Total embeddings:", len(vectors))

    if len(chunks) != len(vectors):
        raise ValueError("Chunks and embeddings count mismatch!")

    # Step 2: Initialize embedding model
    embedding_model = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001"
    )

    # Step 3: Create vector store
    vector_store = InMemoryVectorStore(embedding_model)

    # Step 4: Store existing vectors
    for chunk, vector in zip(chunks, vectors):

        document_id = str(uuid.uuid4())

        vector_store.store[document_id] = {
            "id": document_id,
            "vector": vector,
            "text": chunk.page_content,
            "metadata": chunk.metadata
        }

    print("\nVector database created successfully!")
    print("Documents stored:", len(vector_store.store))

    return vector_store


if __name__ == "__main__":
    create_vector_database()
