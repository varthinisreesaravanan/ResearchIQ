import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def isolated_data_dir(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    monkeypatch.setenv("RESEARCHIQ_DATA_DIR", str(data_dir))
    monkeypatch.setenv("RESEARCHIQ_EMBEDDER", "hashing")
    # Reset module caches between tests.
    from ui import auth, data

    auth.init_db()
    data.clear_cache()
    yield data_dir
    data.clear_cache()


@pytest.fixture
def make_pdf(tmp_path):
    def factory(name: str = "sample.pdf", text: str = "Retrieval augmented generation overview."):
        path = tmp_path / name
        _write_simple_pdf(path, text)
        return path

    return factory


def _write_simple_pdf(path: Path, text: str) -> None:
    """Write a minimal, valid PDF containing one page of text."""
    content_stream = f"BT /F1 12 Tf 72 720 Td ({_escape(text)}) Tj ET".encode("latin-1")
    objects = []
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objects.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    objects.append(
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
    )
    objects.append(b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
    objects.append(
        b"5 0 obj\n<< /Length %d >>\nstream\n" % len(content_stream)
        + content_stream
        + b"\nendstream\nendobj\n"
    )

    body = b"".join(objects)
    header = b"%PDF-1.4\n"
    offsets = []
    cursor = len(header)
    for obj in objects:
        offsets.append(cursor)
        cursor += len(obj)
    xref_offset = cursor
    xref = b"xref\n0 %d\n" % (len(objects) + 1)
    xref += b"0000000000 65535 f \n"
    for offset in offsets:
        xref += f"{offset:010d} 00000 n \n".encode("ascii")
    trailer = (
        b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
        % (len(objects) + 1, xref_offset)
    )
    path.write_bytes(header + body + xref + trailer)


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")