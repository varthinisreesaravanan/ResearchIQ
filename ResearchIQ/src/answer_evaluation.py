
from rag_pipeline import answer_research_question
from llm_generator import generate_answer
import csv
import json
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent.parent

TEST_QUESTIONS = [
    "What is Retrieval Augmented Generation?",
    "How does RAG improve large language models?",
    "What are the benefits of retrieval augmented generation?",
    "What is the role of a retriever in a RAG system?",
    "How can RAG systems be evaluated?"
]


def evaluate_answer(question, answer, sources):
    evaluation_prompt = f"""
You are an evaluator for a research paper question-answering system.

Question:
{question}

Generated Answer:
{answer}

Retrieved Research Paper Sources:
{sources}

Evaluate the generated answer using only the supplied information.

Give:
1. Correctness score from 0 to 5.
2. Faithfulness score from 0 to 5.
3. Brief reason for your scores.

Return ONLY valid JSON in this format:
{{
    "correctness_score": 0,
    "faithfulness_score": 0,
    "reason": "Your explanation"
}}
"""

    result = generate_answer(evaluation_prompt)

    try:
        result = result.replace("```json", "").replace("```", "").strip()
        return json.loads(result)
    except (json.JSONDecodeError, AttributeError):
        return {
            "correctness_score": 0,
            "faithfulness_score": 0,
            "reason": "Evaluation response could not be parsed."
        }


def evaluate_answers():
    print("Starting ResearchIQ Answer Quality Evaluation...")

    results_file = PROJECT_FOLDER / "answer_evaluation_results.csv"

    total_correctness = 0
    total_faithfulness = 0

    with open(results_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Question",
            "Generated Answer",
            "Correctness Score (0-5)",
            "Faithfulness Score (0-5)",
            "Evaluation Reason"
        ])

        for index, question in enumerate(TEST_QUESTIONS, start=1):
            print(f"\nEvaluating Question {index}: {question}")

            result = answer_research_question(question)

            answer = result["answer"]
            sources = result["sources"]

            evaluation = evaluate_answer(
                question,
                answer,
                sources
            )

            correctness = evaluation["correctness_score"]
            faithfulness = evaluation["faithfulness_score"]
            reason = evaluation["reason"]

            total_correctness += correctness
            total_faithfulness += faithfulness

            writer.writerow([
                question,
                answer,
                correctness,
                faithfulness,
                reason
            ])

            print("Correctness:", correctness, "/ 5")
            print("Faithfulness:", faithfulness, "/ 5")
            print("Reason:", reason)

    average_correctness = total_correctness / len(TEST_QUESTIONS)
    average_faithfulness = total_faithfulness / len(TEST_QUESTIONS)

    print("\n========== FINAL EVALUATION ==========")
    print("Average Correctness:", round(average_correctness, 2), "/ 5")
    print("Average Faithfulness:", round(average_faithfulness, 2), "/ 5")
    print("Correctness Percentage:", round(average_correctness / 5 * 100, 2), "%")
    print("Faithfulness Percentage:", round(average_faithfulness / 5 * 100, 2), "%")

    print("\nResults saved to:", results_file)


if __name__ == "__main__":
    evaluate_answers()
