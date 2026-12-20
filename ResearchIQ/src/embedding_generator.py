
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from document_loader import load_research_papers
import joblib
import time

# Project paths
PROJECT_FOLDER = Path(__file__).resolve().parent.parent
MODEL_FOLDER = PROJECT_FOLDER / "models"
MODEL_FOLDER.mkdir(exist_ok=True)

# Load API key
load_dotenv(PROJECT_FOLDER / ".env")


def generate_embeddings():

    # Step 1: Load PDF documents
    documents = load_research_papers()

    # Step 2: Split documents into chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = text_splitter.split_documents(documents)
    texts = [chunk.page_content for chunk in chunks]

    print("\nTotal chunks:", len(chunks))

    # Step 3: Initialize Gemini embedding model
    embedding_model = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001"
    )

    # Step 4: Check previously saved embeddings
    cache_file = MODEL_FOLDER / "gemini_embeddings.pkl"
    vectors = []

    if cache_file.exists():

        saved_data = joblib.load(cache_file)

        saved_chunks = saved_data.get("chunks", [])

        saved_texts = saved_data.get(
            "texts",
            [chunk.page_content for chunk in saved_chunks]
        )

        saved_vectors = saved_data.get("vectors", [])

        if (
            saved_data.get("total_chunks") == len(chunks)
            and saved_texts == texts
            and len(saved_vectors) <= len(chunks)
        ):

            vectors = saved_vectors

            print(
                "\nResuming from saved embeddings:",
                len(vectors)
            )

        else:
            print("\nCache mismatch. Starting fresh.")

    # Step 5: Generate remaining embeddings
    batch_size = 40

    for start in range(len(vectors), len(texts), batch_size):

        batch = texts[start:start + batch_size]

        print(
            f"\nProcessing chunks {start + 1} "
            f"to {start + len(batch)}"
        )

        batch_vectors = embedding_model.embed_documents(batch)

        vectors.extend(batch_vectors)

        # Save progress
        joblib.dump(
            {
                "total_chunks": len(chunks),
                "texts": texts,
                "chunks": chunks,
                "vectors": vectors
            },
            cache_file
        )

        print("Batch saved successfully!")

        if start + batch_size < len(texts):

            print("Waiting 65 seconds...")
            time.sleep(65)

    # Step 6: Display results
    print("\nEmbedding generation completed!")
    print("Total chunks:", len(chunks))
    print("Total embeddings:", len(vectors))
    print("Embedding dimensions:", len(vectors[0]))

    return chunks, vectors


if __name__ == "__main__":
    generate_embeddings()
