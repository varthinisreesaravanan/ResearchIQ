
from retriever import get_retriever
import csv
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent.parent

# Test questions
TEST_QUESTIONS = [
    "What is Retrieval Augmented Generation?",
    "How does RAG improve large language models?",
    "What are the benefits of retrieval augmented generation?",
    "What is the role of a retriever in a RAG system?",
    "How can RAG systems be evaluated?"
]


def evaluate_retrieval():

    print("Starting ResearchIQ Retrieval Evaluation...")

    retriever = get_retriever()

    results_file = PROJECT_FOLDER / "evaluation_results.csv"

    with open(
        results_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Question",
            "Retrieved Source",
            "Page",
            "Retrieved Content",
            "Is Relevant? (Yes/No)"
        ])

        for index, question in enumerate(
            TEST_QUESTIONS, start=1
        ):

            print(f"\nTest Question {index}: {question}")

            documents = retriever.invoke(question)

            for document in documents:

                source = Path(
                    document.metadata.get("source", "Unknown")
                ).name

                page = document.metadata.get("page", "Unknown")

                writer.writerow([
                    question,
                    source,
                    page,
                    document.page_content,
                    ""
                ])

                print("Source:", source)
                print("Page:", page)

    print("\nRetrieval evaluation completed!")
    print("Results saved to:", results_file)
    print(
        "\nOpen evaluation_results.csv and manually "
        "mark each retrieved chunk Yes or No."
    )


if __name__ == "__main__":
    evaluate_retrieval()
