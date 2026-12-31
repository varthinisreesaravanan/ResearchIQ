from io import BytesIO

from pypdf import PdfReader

from src import comparison, llm_generator
from ui import auth, data


def _indexed_user(make_pdf):
    user = auth.create_user("Researcher", "researcher@example.com", "password123")
    paths = []
    for name, subject in [
        ("alpha.pdf", "Graph neural networks use citation networks and improve classification accuracy."),
        ("beta.pdf", "Transformer models evaluate biomedical datasets and report higher recall."),
        ("gamma.pdf", "Random forests use climate observations and measure prediction error."),
    ]:
        pdf = make_pdf(name, subject * 12)
        paths.append(data.save_upload(user["id"], name, pdf.read_bytes()))
    data.index_pdfs(user["id"], paths)
    return user


def test_comparison_restricts_to_selected_two_papers(make_pdf, monkeypatch):
    user = _indexed_user(make_pdf)
    monkeypatch.setattr(llm_generator, "generate_answer", lambda question, context: "Grounded comparison")
    answer, sources, retrieved = comparison.compare_papers(
        user["id"], ["alpha.pdf", "beta.pdf"], question="Compare methods"
    )
    assert answer == "Grounded comparison"
    assert {item["chunk"]["source"] for item in retrieved} == {"alpha.pdf", "beta.pdf"}
    assert {item["source"] for item in sources} == {"alpha.pdf", "beta.pdf"}
    assert all(item["passages"] for item in sources)


def test_automatic_comparison_supports_more_than_two_papers(make_pdf, monkeypatch):
    user = _indexed_user(make_pdf)
    monkeypatch.setattr(llm_generator, "generate_answer", lambda question, context: "Structured report")
    answer, sources, _ = comparison.compare_papers(
        user["id"], ["alpha.pdf", "beta.pdf", "gamma.pdf"], automatic=True
    )
    assert answer == "Structured report"
    assert {item["source"] for item in sources} == {"alpha.pdf", "beta.pdf", "gamma.pdf"}
    assert auth.list_questions(user["id"])[0]["answer"] == answer


def test_comparison_pdf_download_is_valid():
    payload = comparison.build_report_pdf(
        "Comparison", "Objective and method discussion. " * 30,
        [{"source": "paper.pdf", "page": 2}],
    )
    reader = PdfReader(BytesIO(payload))
    assert len(reader.pages) >= 1
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "Comparison" in text
    assert "paper.pdf, page 3" in text


def test_retrieval_filter_never_returns_unselected_paper(make_pdf):
    user = _indexed_user(make_pdf)
    results = data.retrieve(user["id"], "research datasets", sources={"beta.pdf"})
    assert results
    assert {item["chunk"]["source"] for item in results} == {"beta.pdf"}
