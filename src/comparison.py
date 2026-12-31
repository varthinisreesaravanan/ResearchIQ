"""Evidence-grounded comparison and compact PDF report helpers."""

from __future__ import annotations

from typing import Iterable

from ui import auth, data
from src import llm_generator


COMPARISON_PROMPT = """Compare the selected research papers using only the evidence below.
Write a structured report with these headings: Overview; Research objectives and
problems; Methodologies, algorithms, and techniques; Datasets; Experimental results
and findings; Limitations; Future research; Similarities; Major differences; Overall
analysis. Cite every factual claim inline with the exact filename and page number from
the evidence. Clearly say when a category is not stated in a paper. Do not infer missing
details or invent findings, data, or citations."""


def _context(retrieved: list[dict]) -> str:
    return "\n\n".join(
        f"[Evidence {i}: {item['chunk']['source']} (page {int(item['chunk']['page']) + 1})]\n"
        f"{item['chunk']['text']}"
        for i, item in enumerate(retrieved, 1)
    )


def compare_papers(
    user_id: str,
    paper_names: Iterable[str],
    question: str | None = None,
    automatic: bool = False,
) -> tuple[str, list[dict], list[dict]]:
    """Compare indexed papers owned by this user; return answer, citations, evidence."""
    selected = list(dict.fromkeys(str(name) for name in paper_names))
    available = {paper.name for paper in data.list_papers(user_id) if paper.indexed}
    if len(selected) < 2:
        raise data.DataError("Select at least two indexed papers to compare.")
    if any(name not in available for name in selected):
        raise data.DataError("One or more selected papers are unavailable or not indexed.")

    if automatic:
        query = (
            "research objective problem methodology algorithm technique dataset results "
            "findings limitations future work contributions"
        )
        task = COMPARISON_PROMPT
    else:
        task = (question or "").strip()
        if not task:
            raise data.DataError("Enter a comparison question.")
        query = task

    # Retrieve separately per selected paper so one long paper cannot crowd out another.
    embedder = data.get_embedder()
    retrieved: list[dict] = []
    for name in selected:
        retrieved.extend(data.retrieve(user_id, query, k=4 if automatic else 5,
                                       embedder=embedder, sources={name}))
    if not retrieved:
        raise data.DataError("No extractable indexed evidence was found in those papers.")

    prompt = f"{task}\n\nSelected papers: {', '.join(selected)}"
    answer = llm_generator.generate_answer(
        prompt, _context(retrieved)
    )
    citations = data.unique_sources(retrieved)
    auth.save_question(user_id, "Paper comparison: " + ("Automatic report" if automatic else task),
                       answer, citations)
    return answer, citations, retrieved


def build_report_pdf(title: str, body: str, citations: list[dict]) -> bytes:
    """Build a small dependency-free, multi-page PDF using the built-in Helvetica font."""
    text = f"{title}\n\n{body}\n\nSources\n" + "\n".join(
        f"- {item['source']}, page {int(item['page']) + 1}" for item in citations
    )
    lines: list[str] = []
    for paragraph in text.splitlines():
        if not paragraph:
            lines.append("")
            continue
        while len(paragraph) > 88:
            split_at = paragraph.rfind(" ", 0, 89)
            if split_at < 1:
                split_at = 88
            lines.append(paragraph[:split_at])
            paragraph = paragraph[split_at:].lstrip()
        lines.append(paragraph)
    pages = [lines[i:i + 48] for i in range(0, len(lines), 48)] or [[]]

    def pdf_escape(value: str) -> bytes:
        safe = value.encode("cp1252", errors="replace").decode("cp1252")
        return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").encode("cp1252")

    objects: list[bytes] = []
    page_ids = [4 + i * 2 for i in range(len(pages))]
    content_ids = [page_id + 1 for page_id in page_ids]
    kids = b" ".join(f"{pid} 0 R".encode() for pid in page_ids)
    objects.extend([
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [" + kids + f"] /Count {len(pages)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ])
    for page_id, content_id, page_lines in zip(page_ids, content_ids, pages):
        stream = bytearray(b"BT /F1 10 Tf 50 745 Td 14 TL\n")
        for line in page_lines:
            stream.extend(b"(" + pdf_escape(line) + b") Tj T*\n")
        stream.extend(b"ET")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode()
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + bytes(stream) + b"\nendstream")

    result = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(result)
    result.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        result.extend(f"{offset:010d} 00000 n \n".encode())
    result.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return bytes(result)
