
from retriever import get_retriever
from llm_generator import generate_answer


def answer_research_question(question):

    # Step 1: Retrieve relevant research paper chunks
    retriever = get_retriever()
    retrieved_documents = retriever.invoke(question)

    if not retrieved_documents:
        return {
            "answer": "No relevant information found in the research papers.",
            "sources": []
        }

    # Step 2: Combine retrieved information
    context = ""

    for index, document in enumerate(retrieved_documents, start=1):
        source = document.metadata.get("source", "Unknown")
        page = document.metadata.get("page", "Unknown")

        context += (
            f"\nSource {index}: {source}, Page: {page}\n"
            f"{document.page_content}\n"
        )

    # Step 3: Create prompt for Gemini
    prompt = f"""
You are ResearchIQ, an intelligent research paper analysis assistant.

Answer the user's question using ONLY the research paper context below.

Instructions:
1. Give a clear and easy-to-understand answer.
2. Do not invent information.
3. If the answer is not available in the context, clearly say so.
4. Mention relevant source filenames and page numbers.
5. Organize the answer with headings when useful.

Research Paper Context:
{context}

User Question:
{question}

Answer:
"""

    # Step 4: Generate answer using Gemini
    answer = generate_answer(prompt)

    # Step 5: Collect source details
    sources = []

    for document in retrieved_documents:
        sources.append({
            "source": document.metadata.get("source", "Unknown"),
            "page": document.metadata.get("page", "Unknown")
        })

    return {
        "answer": answer,
        "sources": sources
    }


if __name__ == "__main__":

    question = "What is Retrieval Augmented Generation?"

    result = answer_research_question(question)

    print("\nResearchIQ Answer:\n")
    print(result["answer"])

    print("\nSources:\n")

    for source in result["sources"]:
        print("File:", source["source"])
        print("Page:", source["page"])
        print("-" * 40)
