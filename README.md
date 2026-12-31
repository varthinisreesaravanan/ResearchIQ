# ResearchIQ

## ResearchIQ v5.0 additions

- **Multi-Paper Comparison** retrieves evidence only from the selected indexed PDFs and supports a structured automatic report or repeated custom comparison questions. Reports include filename/page citations and can be downloaded as PDF.
- **Citation Evidence** lets users open a cited source, inspect the extracted passage, and view the original PDF at the cited page. PDFs without extractable text remain viewable, with an explicit notice that text evidence is unavailable.
- Answer history stores the retrieved page passages alongside citation metadata so evidence remains available when users return to saved answers.

Dynamic multi-user Retrieval-Augmented Generation (RAG) research paper analysis and question-answering system.

ResearchIQ lets each registered user upload their own PDFs, index them locally with a quantized ONNX embedding model (zero embedding API calls), and ask grounded questions answered by Google Gemini with filename and page-level citations. Every question and cited answer is saved privately per user in SQLite.

## Features

- Secure email and password registration and login (PBKDF2-HMAC-SHA256, 200,000 iterations).
- Strict per-user isolation for PDFs, vector indexes, and question history.
- Local ONNX embeddings (`Qdrant/bge-small-en-v1.5-onnx-q`, 384 dimensions, ~33 MB).
- Fast NumPy cosine-similarity retrieval (top-5).
- Grounded Gemini answers with citation pills.
- Persistent Recent Questions history across logins.
- Dark/Light gradient theme with URL query-parameter navigation.
- Live workspace analytics with Altair.

## Project layout

```
app.py                 Streamlit entry point, auth gate, sidebar, routing
ui/auth.py             SQLite schema, PBKDF2 auth, Q&A CRUD
ui/data.py             PDF parsing, chunking, ONNX embeddings, cosine RAG
ui/pages.py            Auth, Home, My Papers, AI Assistant, Recent, Insights
ui/theme.py            Dark/Light design tokens and Altair config
ui/components.py       KPI cards, headers, citation pills
src/llm_generator.py   Gemini answer synthesis (one call per question)
assets/style.css       Gradient theme and component styles
.streamlit/config.toml Streamlit configuration
evaluation/            Precision@5 and LLM-judge evaluation artifacts
tests/                 Unit, isolation, data, and UI smoke tests
```

## Local setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # then edit GOOGLE_API_KEY
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Create a `.env` file in the project root:

```
GOOGLE_API_KEY=your_google_gemini_api_key_here
```

The first indexing run downloads the ~33 MB ONNX model into the Hugging Face cache. After that, indexing uses no network and no embedding API calls.

## Running tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use a temporary data directory and a deterministic hashing embedder so they run offline and quickly. Set `RESEARCHIQ_EMBEDDER=onnx` to exercise the real ONNX model.

## Evaluation

```powershell
cd evaluation
python compute_metrics.py
```

## Cloud deployment (Render)

- Root Directory: project root (where `app.py` lives)
- Build Command: `pip install -r requirements.txt`
- Start Command: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`
- Set `GOOGLE_API_KEY` in Render Environment Variables.
- Render free-tier disk is ephemeral; attach a persistent disk to `data/` for durable user data.

## Troubleshooting

- `No module named streamlit`: use `.\.venv\Scripts\python.exe -m streamlit run app.py`.
- `GOOGLE_API_KEY is missing`: place `.env` next to `app.py` or set the env var.
- `No extractable text`: the PDF is scanned/image-only; use a text-based PDF (OCR planned).
- `Old UI after edits`: restart Streamlit.
