"""Per-user PDF ingestion, local ONNX embeddings, and cosine RAG retrieval."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import re
import shutil
import threading
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Protocol

import numpy as np
import pypdf
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ui import auth

EMBEDDING_MODEL = "Qdrant/bge-small-en-v1.5-onnx-q"
EMBEDDING_DIM = 384
MAX_SEQUENCE_LENGTH = 512
CHUNK_SIZE = 1500
CHUNK_OVERLAP = 180
TOP_K = 5
INDEX_FILENAME = "embeddings.pkl"
SAFE_USER_ID_RE = re.compile(r"^[0-9a-fA-F\-]{36}$")
SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._\- ]+")


class DataError(Exception):
    """A user-facing data or indexing error."""


@dataclass(frozen=True)
class PageText:
    index: int
    text: str


@dataclass(frozen=True)
class PdfContent:
    source: str
    pages: list[PageText]
    total_pages: int


@dataclass(frozen=True)
class Chunk:
    text: str
    source: str
    page: int
    chunk_index: int


@dataclass(frozen=True)
class PaperInfo:
    name: str
    size: int
    chunk_count: int
    indexed: bool


@dataclass(frozen=True)
class IndexSummary:
    indexed_files: int
    skipped_files: int
    total_chunks: int
    added_chunks: int
    empty_files: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class Embedder(Protocol):
    name: str
    dim: int

    def embed(
        self, texts: list[str], batch_size: int = 16, progress: Callable[[float, str], None] | None = None
    ) -> np.ndarray: ...


def _data_dir() -> Path:
    return Path(os.getenv("RESEARCHIQ_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))


def user_dir(user_id: str) -> Path:
    if not SAFE_USER_ID_RE.match(user_id or ""):
        raise DataError("Invalid user identifier.")
    return _data_dir() / "users" / user_id


def papers_dir(user_id: str) -> Path:
    return user_dir(user_id) / "papers"


def index_path(user_id: str) -> Path:
    return user_dir(user_id) / INDEX_FILENAME


def ensure_user_dirs(user_id: str) -> Path:
    path = papers_dir(user_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def sanitize_filename(name: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise DataError("Invalid filename.")
    if "/" in name or "\\" in name or "\x00" in name:
        raise DataError("Filename may not contain path separators.")
    if ".." in name:
        raise DataError("Filename may not contain path traversal sequences.")
    raw = Path(name).name
    if not raw or raw in {".", ".."}:
        raise DataError("Invalid filename.")
    cleaned = SAFE_FILENAME_RE.sub("_", raw).strip(" .")
    if not cleaned or cleaned in {".", ".."}:
        raise DataError("Filename may not be empty.")
    if len(cleaned) > 180:
        cleaned = cleaned[:176] + Path(cleaned).suffix
    if not cleaned.lower().endswith(".pdf"):
        cleaned = cleaned + ".pdf"
    if Path(cleaned).name != cleaned:
        raise DataError("Invalid filename.")
    return cleaned


def _validate_user_id(user_id: str) -> None:
    if not SAFE_USER_ID_RE.match(user_id or ""):
        raise DataError("Invalid user identifier.")


def safe_paper_path(user_id: str, filename: str) -> Path:
    _validate_user_id(user_id)
    papers = papers_dir(user_id).resolve()
    target = (papers / sanitize_filename(filename)).resolve()
    if not target.is_relative_to(papers):
        raise DataError("Requested path escapes the user workspace.")
    return target


def _normalize_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return (matrix / norms).astype(np.float32)


def extract_pdf(path: Path) -> PdfContent:
    if not path.exists() or not path.is_file():
        raise DataError(f"PDF not found: {path.name}")
    try:
        reader = pypdf.PdfReader(str(path))
    except Exception as exc:
        raise DataError(f"Could not open PDF: {path.name}") from exc
    pages: list[PageText] = []
    for index, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
        if text:
            pages.append(PageText(index=index, text=text))
    return PdfContent(source=path.name, pages=pages, total_pages=len(reader.pages))


def _split_text(text: str) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    return splitter.split_text(text)


def split_pdf(content: PdfContent) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in content.pages:
        try:
            parts = _split_text(page.text)
        except Exception:
            parts = []
        for position, part in enumerate(parts):
            if part.strip():
                chunks.append(Chunk(text=part.strip(), source=content.source, page=page.index, chunk_index=position))
    return chunks


class HashingEmbedder:
    """Deterministic 384-dimensional fallback used for offline tests and smoke runs."""

    name = "hashing-fallback"
    dim = EMBEDDING_DIM

    def embed(
        self,
        texts: list[str],
        batch_size: int = 64,
        progress: Callable[[float, str], None] | None = None,
    ) -> np.ndarray:
        matrix = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in re.findall(r"[A-Za-z0-9]+", text.lower()):
                h = hashlib.sha256(token.encode("utf-8")).digest()
                for j in range(0, len(h), 4):
                    index = int.from_bytes(h[j : j + 4], "little") % self.dim
                    matrix[row, index] += 1.0
            if progress is not None and texts:
                progress((row + 1) / len(texts), "Embedding (fallback)")
        return _normalize_rows(matrix)


class LocalONNXEmbedder:
    """Local BGE-small embedding engine backed by ONNX Runtime and Hugging Face tokenizers."""

    def __init__(self, model_id: str = EMBEDDING_MODEL) -> None:
        self.model_id = model_id
        self.name = model_id
        self.dim = EMBEDDING_DIM
        self._load()

    def _load(self) -> None:
        try:
            from huggingface_hub import snapshot_download
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise DataError(
                "Local embedding dependencies are missing. Install requirements.txt."
            ) from exc

        try:
            directory = snapshot_download(
                repo_id=self.model_id,
                allow_patterns=[
                    "*.onnx",
                    "tokenizer.json",
                    "tokenizer_config.json",
                    "vocab.txt",
                    "config.json",
                ],
            )
        except Exception as exc:
            raise DataError(
                "The local embedding model could not be downloaded. Check your network "
                "connection and try again; the first run downloads about 33 MB."
            ) from exc

        directory = Path(directory)
        onnx_candidates = sorted(directory.glob("*.onnx"))
        preferred = [p for p in onnx_candidates if "optimized" in p.name.lower()]
        if preferred:
            onnx_path = preferred[0]
        elif onnx_candidates:
            onnx_path = onnx_candidates[0]
        else:
            raise DataError("No ONNX model file was found after download.")

        tokenizer_path = directory / "tokenizer.json"
        if not tokenizer_path.exists():
            raise DataError("The tokenizer file was not found after download.")

        self.onnx_path = onnx_path
        self.tokenizer_path = tokenizer_path
        self._tokenizer_module = Tokenizer
        self.tokenizer = Tokenizer.from_file(str(tokenizer_path))
        self.tokenizer.enable_truncation(max_length=MAX_SEQUENCE_LENGTH)
        try:
            self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        except Exception:
            pass

        options = ort.SessionOptions()
        options.intra_op_num_threads = 0
        options.inter_op_num_threads = 0
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        try:
            self.session = ort.InferenceSession(
                str(onnx_path), sess_options=options, providers=["CPUExecutionProvider"]
            )
        except Exception as exc:
            raise DataError(f"Could not start the ONNX embedding session: {exc}") from exc
        self._input_names = [inp.name for inp in self.session.get_inputs()]
        self._pad_id = 0
        vocab = self.tokenizer.get_vocab()
        if "[PAD]" in vocab:
            self._pad_id = vocab["[PAD]"]

    def _encode_batch(self, texts: list[str]) -> tuple[np.ndarray, np.ndarray]:
        encodings = self.tokenizer.encode_batch(texts)
        max_len = max((len(enc.ids) for enc in encodings), default=1)
        max_len = min(max_len, MAX_SEQUENCE_LENGTH)
        input_ids = np.full((len(texts), max_len), self._pad_id, dtype=np.int64)
        attention_mask = np.zeros((len(texts), max_len), dtype=np.int64)
        for row, enc in enumerate(encodings):
            length = min(len(enc.ids), max_len)
            input_ids[row, :length] = enc.ids[:length]
            attention_mask[row, :length] = 1
        return input_ids, attention_mask

    def embed(
        self,
        texts: list[str],
        batch_size: int = 16,
        progress: Callable[[float, str], None] | None = None,
    ) -> np.ndarray:
        if not texts:
            return np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
        order = sorted(range(len(texts)), key=lambda index: len(texts[index]))
        result = np.empty((len(texts), EMBEDDING_DIM), dtype=np.float32)
        for start in range(0, len(order), batch_size):
            batch_indices = order[start : start + batch_size]
            batch_texts = [texts[i] for i in batch_indices]
            input_ids, attention_mask = self._encode_batch(batch_texts)
            feed: dict[str, Any] = {}
            for name in self._input_names:
                if name == "input_ids":
                    feed[name] = input_ids
                elif name == "attention_mask":
                    feed[name] = attention_mask
                elif "token_type" in name:
                    feed[name] = np.zeros_like(input_ids)
                elif "position_ids" in name:
                    feed[name] = np.broadcast_to(
                        np.arange(input_ids.shape[1], dtype=np.int64), input_ids.shape
                    )
            outputs = self.session.run(None, feed)
            candidate = None
            for output in outputs:
                if output.ndim == 3 and output.shape[-1] == EMBEDDING_DIM:
                    candidate = output[:, 0, :].astype(np.float32)
                    break
                if output.ndim == 2 and output.shape[-1] == EMBEDDING_DIM:
                    candidate = output.astype(np.float32)
                    break
            if candidate is None:
                raise DataError("The ONNX model returned an unexpected output shape.")
            normalized = _normalize_rows(candidate)
            for position, original_index in enumerate(batch_indices):
                result[original_index] = normalized[position]
            if progress is not None:
                done = min(start + len(batch_indices), len(order))
                progress(done / len(order), f"Embedding {done}/{len(order)} chunks")
        return result


def get_embedder(embedder: Embedder | None = None) -> Embedder:
    if embedder is not None:
        return embedder
    mode = os.getenv("RESEARCHIQ_EMBEDDER", "onnx").strip().lower()
    if mode == "hashing":
        return HashingEmbedder()
    return LocalONNXEmbedder()


# ---------- index cache ----------

_CACHE: dict[str, tuple[str, dict[str, Any]]] = {}
_CACHE_LOCK = threading.RLock()


def _index_signature(user_id: str, embedder_name: str) -> str:
    directory = papers_dir(user_id)
    entries = []
    for path in sorted(directory.glob("*.pdf")):
        stat = path.stat()
        entries.append((path.name, stat.st_mtime_ns, stat.st_size))
    return embedder_name + "|" + json.dumps(entries, sort_keys=True)


def clear_user_cache(user_id: str) -> None:
    with _CACHE_LOCK:
        _CACHE.pop(user_id, None)


def clear_cache() -> None:
    with _CACHE_LOCK:
        _CACHE.clear()


def _read_index_model(user_id: str) -> str | None:
    path = index_path(user_id)
    if not path.exists():
        return None
    try:
        with path.open("rb") as handle:
            data = pickle.load(handle)
    except (pickle.UnpicklingError, OSError, EOFError):
        return None
    if isinstance(data, dict):
        model = data.get("embedding_model")
        if isinstance(model, str):
            return model
    return None


def _load_index_from_disk(user_id: str, expected_model: str | None = None) -> dict[str, Any] | None:
    path = index_path(user_id)
    if not path.exists():
        return None
    try:
        with path.open("rb") as handle:
            data = pickle.load(handle)
    except (pickle.UnpicklingError, OSError, EOFError):
        return None
    if not isinstance(data, dict):
        return None
    if expected_model is not None and data.get("embedding_model") != expected_model:
        return None
    if int(data.get("dim", 0)) != EMBEDDING_DIM:
        return None
    vectors = data.get("vectors")
    chunks = data.get("chunks")
    if not isinstance(chunks, list) or not isinstance(vectors, np.ndarray):
        return None
    if vectors.shape[0] != len(chunks):
        return None
    return data


def get_index(user_id: str, embedder_name: str | None = None) -> dict[str, Any] | None:
    ensure_user_dirs(user_id)
    if embedder_name is None:
        embedder_name = _read_index_model(user_id)
    signature = _index_signature(user_id, embedder_name or "unknown")
    with _CACHE_LOCK:
        cached = _CACHE.get(user_id)
        if cached and cached[0] == signature:
            return cached[1]
    data = _load_index_from_disk(user_id, embedder_name)
    if data is None:
        return None
    with _CACHE_LOCK:
        _CACHE[user_id] = (signature, data)
    return data


def save_index(user_id: str, chunks: list[Chunk], vectors: np.ndarray, embedder_name: str) -> None:
    ensure_user_dirs(user_id)
    payload = {
        "embedding_model": embedder_name,
        "dim": EMBEDDING_DIM,
        "total_chunks": len(chunks),
        "chunks": [asdict(chunk) for chunk in chunks],
        "vectors": vectors.astype(np.float32),
    }
    with index_path(user_id).open("wb") as handle:
        pickle.dump(payload, handle, protocol=pickle.HIGHEST_PROTOCOL)
    clear_user_cache(user_id)


def index_pdfs(
    user_id: str,
    pdf_paths: Iterable[Path],
    embedder: Embedder | None = None,
    progress: Callable[[float, str], None] | None = None,
) -> IndexSummary:
    _validate_user_id(user_id)
    embedder = get_embedder(embedder)
    ensure_user_dirs(user_id)
    paths = [Path(path) for path in pdf_paths]
    # Ensure every supplied path resolves inside the user's papers directory.
    papers = papers_dir(user_id).resolve()
    for path in paths:
        resolved = path.resolve()
        if not resolved.is_relative_to(papers):
            raise DataError("A requested PDF is outside the user's workspace.")

    existing = get_index(user_id, embedder.name)
    existing_chunks: list[dict[str, Any]] = existing["chunks"] if existing else []
    existing_vectors = existing["vectors"] if existing else None
    existing_names = {chunk.get("source") for chunk in existing_chunks}
    compatible = existing is not None and existing.get("embedding_model") == embedder.name

    if not compatible and existing is not None:
        # Transparent cache migration: rebuild from every PDF on disk.
        existing_chunks = []
        existing_vectors = None
        existing_names = set()
        paths = sorted(papers.glob("*.pdf"))

    new_chunks: list[Chunk] = []
    empty_files: list[str] = []
    warnings: list[str] = []
    skipped = 0
    for path in paths:
        if path.name in existing_names:
            skipped += 1
            continue
        content = extract_pdf(path)
        chunks = split_pdf(content)
        if not content.pages or not chunks:
            empty_files.append(path.name)
            warnings.append(
                f"{path.name} has no extractable text (it may be a scanned PDF)."
            )
            continue
        new_chunks.extend(chunks)

    if not new_chunks:
        summary = IndexSummary(
            indexed_files=0,
            skipped_files=skipped,
            total_chunks=len(existing_chunks),
            added_chunks=0,
            empty_files=empty_files,
            warnings=warnings,
        )
        return summary

    texts = [chunk.text for chunk in new_chunks]
    total_new = len(texts)
    total_chunks_after = len(existing_chunks) + total_new

    def embed_progress(fraction: float, message: str) -> None:
        if progress is None:
            return
        base = len(existing_chunks) / total_chunks_after
        progress(base + (fraction * (total_new / total_chunks_after)), message)

    new_vectors = embedder.embed(texts, progress=embed_progress)

    if existing_vectors is None or len(existing_chunks) == 0:
        combined_vectors = new_vectors
    else:
        combined_vectors = np.vstack([existing_vectors, new_vectors]).astype(np.float32)
    combined_chunks = existing_chunks + [asdict(chunk) for chunk in new_chunks]

    payload_chunks = [Chunk(**chunk) for chunk in combined_chunks]
    save_index(user_id, payload_chunks, combined_vectors, embedder.name)

    return IndexSummary(
        indexed_files=len({chunk.source for chunk in new_chunks}),
        skipped_files=skipped,
        total_chunks=len(combined_chunks),
        added_chunks=len(new_chunks),
        empty_files=empty_files,
        warnings=warnings,
    )


def needs_indexing(user_id: str, embedder_name: str | None = None) -> list[Path]:
    ensure_user_dirs(user_id)
    if embedder_name is None:
        embedder_name = _read_index_model(user_id)
    index = get_index(user_id, embedder_name)
    indexed = {chunk.get("source") for chunk in (index or {}).get("chunks", [])}
    return sorted(path for path in papers_dir(user_id).glob("*.pdf") if path.name not in indexed)


def list_papers(user_id: str, embedder_name: str | None = None) -> list[PaperInfo]:
    ensure_user_dirs(user_id)
    if embedder_name is None:
        embedder_name = _read_index_model(user_id)
    index = get_index(user_id, embedder_name)
    counts: dict[str, int] = {}
    for chunk in (index or {}).get("chunks", []):
        source = chunk.get("source")
        if source:
            counts[source] = counts.get(source, 0) + 1
    indexed_names = set(counts)
    result: list[PaperInfo] = []
    for path in sorted(papers_dir(user_id).glob("*.pdf")):
        stat = path.stat()
        result.append(
            PaperInfo(
                name=path.name,
                size=stat.st_size,
                chunk_count=counts.get(path.name, 0),
                indexed=path.name in indexed_names,
            )
        )
    return result


def delete_paper(user_id: str, filename: str, embedder_name: str | None = None) -> None:
    _validate_user_id(user_id)
    path = safe_paper_path(user_id, filename)
    if path.exists():
        path.unlink()
    if embedder_name is None:
        embedder_name = _read_index_model(user_id)
    index = get_index(user_id, embedder_name)
    if index is None:
        clear_user_cache(user_id)
        return
    old_chunks = index["chunks"]
    old_vectors = index["vectors"]
    keep_indices = [i for i, chunk in enumerate(old_chunks) if chunk.get("source") != filename]
    new_chunks = [old_chunks[i] for i in keep_indices]
    if new_chunks:
        new_vectors = old_vectors[keep_indices].astype(np.float32)
    else:
        new_vectors = np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
    payload_chunks = [Chunk(**chunk) for chunk in new_chunks]
    save_index(user_id, payload_chunks, new_vectors, embedder_name)


def save_upload(user_id: str, filename: str, data: bytes) -> Path:
    _validate_user_id(user_id)
    ensure_user_dirs(user_id)
    safe = sanitize_filename(filename)
    target = papers_dir(user_id) / safe
    if target.exists():
        stem = target.stem
        suffix = target.suffix
        counter = 2
        while True:
            candidate = papers_dir(user_id) / f"{stem}-{counter}{suffix}"
            if not candidate.exists():
                target = candidate
                break
            counter += 1
    target.write_bytes(data)
    return target


def retrieve(
    user_id: str,
    question: str,
    k: int = TOP_K,
    embedder: Embedder | None = None,
    sources: set[str] | None = None,
) -> list[dict[str, Any]]:
    _validate_user_id(user_id)
    embedder = get_embedder(embedder)
    index = get_index(user_id, embedder.name)
    if not index or not index.get("chunks"):
        return []
    all_chunks = index["chunks"]
    selected = [i for i, chunk in enumerate(all_chunks) if sources is None or chunk.get("source") in sources]
    if not selected:
        return []
    vectors = index["vectors"][selected]
    chunks = [all_chunks[i] for i in selected]
    if vectors.shape[0] == 0:
        return []
    query_vector = embedder.embed([question])[0]
    scores = (vectors @ query_vector).astype(np.float32)
    k = min(k, len(chunks))
    if k <= 0:
        return []
    top_indices = np.argsort(scores)[::-1][:k]
    results = []
    for position in top_indices:
        results.append({"chunk": chunks[int(position)], "score": float(scores[int(position)])})
    return results


def unique_sources(retrieved: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, int], dict[str, Any]] = {}
    for item in retrieved:
        chunk = item["chunk"]
        key = (chunk["source"], int(chunk["page"]))
        record = grouped.setdefault(key, {
            "source": chunk["source"], "page": int(chunk["page"]),
            "passages": [],
        })
        passage = str(chunk.get("text", "")).strip()
        if passage and passage not in record["passages"]:
            record["passages"].append(passage)
    return list(grouped.values())


def answer_question(
    user_id: str,
    question: str,
    embedder: Embedder | None = None,
    k: int = TOP_K,
) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    retrieved = retrieve(user_id, question, k=k, embedder=embedder)
    if not retrieved:
        raise DataError(
            "No indexed research papers are available yet. Upload and index a PDF first."
        )
    context_parts = []
    for position, item in enumerate(retrieved, start=1):
        chunk = item["chunk"]
        context_parts.append(
            f"[Source {position}: {chunk['source']} (page {int(chunk['page']) + 1})]\n{chunk['text']}"
        )
    context = "\n\n".join(context_parts)

    try:
        from src import llm_generator
    except ImportError as exc:
        raise DataError("The answer generator is not available.") from exc

    answer = llm_generator.generate_answer(question, context)
    sources = unique_sources(retrieved)
    from ui import auth as auth_module

    auth_module.save_question(user_id, question, answer, sources)
    return answer, sources, retrieved


def chunks_per_paper(user_id: str) -> dict[str, int]:
    index = get_index(user_id, None)
    result: dict[str, int] = {}
    for chunk in (index or {}).get("chunks", []):
        source = chunk.get("source")
        if source:
            result[source] = result.get(source, 0) + 1
    return result


def citation_counts(user_id: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for entry in auth.list_questions(user_id):
        for source in entry.get("sources", []):
            name = source.get("source")
            if name:
                result[name] = result.get(name, 0) + 1
    return result
