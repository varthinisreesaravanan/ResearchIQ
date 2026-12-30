"""Google Gemini answer synthesis (single grounded call per question)."""

from __future__ import annotations

import os
from typing import Any, Iterable

GENERATED_MODEL = "gemini-3.5-flash-lite"
SYSTEM_INSTRUCTION = """You are ResearchIQ, a rigorous academic research assistant.
Answer using ONLY the evidence supplied in the context. Do not use prior knowledge or
invent facts, citations, page numbers, or figures. If the context does not contain the
answer, say clearly that the uploaded papers do not provide enough information.

When a fact comes from the context, cite its source inline using the exact filename and
page number, for example: (transformer.pdf, page 4). Prefer several short citations for
multiple claims. Organize longer answers with a short summary and bullet points or
headings. Be precise, concise, and academic. Never mention that you are an AI or that
you used a language model."""


class LLMError(RuntimeError):
    """Raised when answer synthesis cannot be completed."""


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                text = block.get("text") or block.get("content")
                if isinstance(text, str):
                    parts.append(text)
            elif hasattr(block, "text"):
                parts.append(str(block.text))
        return "\n".join(part for part in parts if part and part.strip()).strip()
    if hasattr(content, "text"):
        return str(content.text).strip()
    return str(content).strip()


def build_prompt(question: str, context: str) -> str:
    return (
        f"{SYSTEM_INSTRUCTION}\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\n"
        "Answer:"
    )


def generate_answer(question: str, context: str, model: str = GENERATED_MODEL) -> str:
    """Synthesize one cited answer with a single Gemini chat-model call."""
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise LLMError(
            "GOOGLE_API_KEY is not set. Add it to the .env file next to app.py "
            "(never commit it) or to your cloud host's environment variables."
        )

    try:
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError as exc:  # pragma: no cover - dependency problem
        raise LLMError(
            "Gemini dependencies are not installed. Run: pip install -r requirements.txt"
        ) from exc

    try:
        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=0.2,
            max_output_tokens=1200,
        )
        prompt = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_INSTRUCTION), ("human", "{question_and_context}")]
        )
        response = llm.invoke(
            prompt.format(question_and_context=build_prompt(question, context))
        )
        answer = _extract_text(response.content)
    except Exception as exc:
        raise LLMError(f"Gemini could not generate an answer: {exc}") from exc

    if not answer:
        raise LLMError("Gemini returned an empty answer. Please try again.")
    return answer