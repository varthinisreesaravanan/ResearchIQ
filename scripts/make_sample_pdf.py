"""Generate a small text-based sample research paper for quick demos."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from conftest import _write_simple_pdf  # noqa: E402


def main() -> None:
    output = Path(__file__).resolve().parent.parent / "sample_paper.pdf"
    text = (
        "ResearchIQ sample paper. Retrieval-Augmented Generation combines a dense retriever "
        "with a generative model. BGE-small embeddings are normalized to unit length. "
        "Cosine similarity reduces to a dot product for normalized vectors. "
        "Citations include filename and page number."
    )
    _write_simple_pdf(output, text)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()