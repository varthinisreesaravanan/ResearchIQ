
from pathlib import Path
from dotenv import load_dotenv
from google import genai
import os

import numpy as np
import joblib
from sklearn.metrics.pairwise import cosine_similarity

MODEL_FOLDER = Path(__file__).resolve().parent.parent / "models"

embeddings = np.load(MODEL_FOLDER / "embeddings.npy")
chunks = np.load(MODEL_FOLDER / "chunks.npy", allow_pickle=True)
vectorizer = joblib.load(MODEL_FOLDER / "tfidf_vectorizer.pkl")


def retrieve_context(query, top_k=5):
    query_vector = vectorizer.transform([query])
    similarities = cosine_similarity(query_vector, embeddings)[0]
    top_indices = np.argsort(similarities)[::-1][:top_k]

    return [
        {"text": str(chunks[i]), "similarity": float(similarities[i])}
        for i in top_indices
    ]

# Load API key
project_folder = Path(__file__).resolve().parent.parent
load_dotenv(project_folder / ".env")

api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    raise ValueError("Google API key not found in .env file")

client = genai.Client(api_key=api_key)


def ask_research_paper(question):

    retrieved = retrieve_context(question, top_k=5)

    context = "\n\n".join(
        item["text"] for item in retrieved
    )

    prompt = f"""
    You are ResearchIQ, an intelligent research paper assistant.

    Answer the question using only the research paper context.

    If the answer is not available in the context,
    clearly mention that.

    Research Paper Context:
    {context}

    Question:
    {question}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return response.text


if __name__ == "__main__":

    question = "What is Retrieval Augmented Generation?"

    answer = ask_research_paper(question)

    print("\nRESEARCHIQ ANSWER:\n")
    print(answer)
