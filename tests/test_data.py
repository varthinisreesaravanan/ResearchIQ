import numpy as np

from ui import data


def test_path_traversal_rejected(make_pdf):
    user = __import__("ui.auth", fromlist=["auth"]).create_user("Alice", "a@x.com", "password123")
    pdf = make_pdf("paper.pdf")
    data.save_upload(user["id"], "paper.pdf", pdf.read_bytes())
    with __import__("pytest").raises(data.DataError):
        data.safe_paper_path(user["id"], "../secret.pdf")
    with __import__("pytest").raises(data.DataError):
        data.safe_paper_path(user["id"], "nested/paper.pdf")


def test_chunking_and_indexing(make_pdf):
    from ui import auth

    user = auth.create_user("Alice", "a@x.com", "password123")
    pdf = make_pdf("paper.pdf", "Retrieval augmented generation improves factuality. " * 50)
    path = data.save_upload(user["id"], "paper.pdf", pdf.read_bytes())

    summary = data.index_pdfs(user["id"], [path])
    assert summary.added_chunks > 0
    assert summary.indexed_files == 1

    index = data.get_index(user["id"])
    assert index is not None
    assert index["embedding_model"] == "hashing-fallback"
    assert index["vectors"].shape[1] == data.EMBEDDING_DIM
    assert len(index["chunks"]) == summary.total_chunks

    # Duplicate filenames are skipped.
    summary2 = data.index_pdfs(user["id"], [path])
    assert summary2.added_chunks == 0


def test_retrieval_returns_top_k(make_pdf):
    from ui import auth

    user = auth.create_user("Alice", "a@x.com", "password123")
    pdf = make_pdf("paper.pdf", "RAG reduces hallucinations by grounding answers. " * 40)
    path = data.save_upload(user["id"], "paper.pdf", pdf.read_bytes())
    data.index_pdfs(user["id"], [path])

    results = data.retrieve(user["id"], "What does RAG improve?", k=3)
    assert len(results) <= 3
    assert all("chunk" in item and "score" in item for item in results)
    assert results[0]["score"] >= results[-1]["score"]


def test_delete_paper_removes_vectors(make_pdf):
    from ui import auth

    user = auth.create_user("Alice", "a@x.com", "password123")
    pdf = make_pdf("paper.pdf", "Some text for indexing. " * 30)
    path = data.save_upload(user["id"], "paper.pdf", pdf.read_bytes())
    data.index_pdfs(user["id"], [path])
    assert data.get_index(user["id"])["total_chunks"] > 0

    data.delete_paper(user["id"], "paper.pdf")
    index = data.get_index(user["id"])
    assert index is None or index["total_chunks"] == 0
    assert not path.exists()


def test_isolation_between_users(make_pdf):
    from ui import auth

    alice = auth.create_user("Alice", "a@x.com", "password123")
    bob = auth.create_user("Bob", "b@x.com", "password123")
    pdf = make_pdf("paper.pdf", "Alice private content. " * 30)
    path = data.save_upload(alice["id"], "paper.pdf", pdf.read_bytes())
    data.index_pdfs(alice["id"], [path])

    assert data.list_papers(bob["id"]) == []
    assert data.get_index(bob["id"]) is None
    assert data.retrieve(bob["id"], "private") == []