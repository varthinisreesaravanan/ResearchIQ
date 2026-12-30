"""Compute Precision@5 and LLM-judge averages from the evaluation CSVs."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def precision_at_k(path: Path, k: int = 5) -> float:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            grouped[row["query_id"]].append(row)
    total = 0
    relevant = 0
    for rows in grouped.values():
        rows.sort(key=lambda item: int(item["retrieved_rank"]))
        for row in rows[:k]:
            total += 1
            if row["relevant"].strip().lower() == "yes":
                relevant += 1
    return relevant / total if total else 0.0


def judge_averages(path: Path) -> tuple[float, float]:
    correctness = []
    faithfulness = []
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            correctness.append(float(row["correctness"]))
            faithfulness.append(float(row["faithfulness"]))
    return (
        sum(correctness) / len(correctness) if correctness else 0.0,
        sum(faithfulness) / len(faithfulness) if faithfulness else 0.0,
    )


if __name__ == "__main__":
    precision = precision_at_k(ROOT / "evaluation_results.csv")
    correctness, faithfulness = judge_averages(ROOT / "answer_evaluation_results.csv")
    print(f"Precision@5: {precision:.3f} ({int(precision * 25)}/25)")
    print(f"LLM-judged correctness: {correctness:.3f}")
    print(f"LLM-judged faithfulness: {faithfulness:.3f}")