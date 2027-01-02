"""Build the ResearchIQ v5.0 project guide PDF."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    PageTemplate,
    PageBreak,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    Preformatted,
)
from reportlab.platypus.tableofcontents import TableOfContents


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "ResearchIQ_v5_Project_Guide.pdf"
PAGE_W, PAGE_H = A4
NAVY = colors.HexColor("#0B1020")
NAVY_2 = colors.HexColor("#151F3B")
BLUE = colors.HexColor("#6C8CFF")
BLUE_LIGHT = colors.HexColor("#EAF0FF")
INK = colors.HexColor("#192238")
MUTED = colors.HexColor("#53617A")
LINE = colors.HexColor("#D7DEEC")
GREEN = colors.HexColor("#159A62")


class GuideDoc(BaseDocTemplate):
    def __init__(self, filename: str):
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=19 * mm,
            rightMargin=19 * mm,
            topMargin=21 * mm,
            bottomMargin=18 * mm,
            title="ResearchIQ v5.0 - Project Guide",
            author="ResearchIQ Project",
            subject="User guide, architecture, technologies, and enhancement roadmap",
        )
        frame = Frame(
            self.leftMargin,
            self.bottomMargin,
            self.width,
            self.height,
            id="normal",
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        )
        self.addPageTemplates([PageTemplate(id="guide", frames=[frame], onPage=self.draw_page)])
        self.toc = None

    def draw_page(self, canvas, doc):
        canvas.saveState()
        if doc.page == 1:
            canvas.setFillColor(NAVY)
            canvas.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
            canvas.setFillColor(colors.HexColor("#17264C"))
            canvas.circle(PAGE_W + 6 * mm, PAGE_H - 28 * mm, 61 * mm, stroke=0, fill=1)
            canvas.setFillColor(colors.HexColor("#202F5E"))
            canvas.circle(PAGE_W + 2 * mm, PAGE_H - 28 * mm, 39 * mm, stroke=0, fill=1)
        else:
            canvas.setFillColor(NAVY)
            canvas.rect(0, PAGE_H - 12 * mm, PAGE_W, 12 * mm, stroke=0, fill=1)
            canvas.setFont("Helvetica-Bold", 8)
            canvas.setFillColor(colors.white)
            canvas.drawString(19 * mm, PAGE_H - 8 * mm, "RESEARCHIQ  /  PROJECT GUIDE")
            canvas.setStrokeColor(LINE)
            canvas.line(19 * mm, 14 * mm, PAGE_W - 19 * mm, 14 * mm)
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(MUTED)
            canvas.drawString(19 * mm, 9 * mm, "ResearchIQ v5.0")
            canvas.drawRightString(PAGE_W - 19 * mm, 9 * mm, f"{doc.page}")
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "SectionTitle":
            title = flowable.getPlainText()
            if title == "Contents":
                return
            key = f"section-{self.seq.nextf('section')}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, 0, False)
            self.notify("TOCEntry", (0, title, self.page, key))


class CoverArt(Flowable):
    def __init__(self):
        super().__init__()
        self.width = PAGE_W - 38 * mm
        self.height = PAGE_H - 45 * mm

    def draw(self):
        c = self.canv
        w, h = self.width, self.height
        c.saveState()
        c.setFillColor(BLUE)
        c.roundRect(0, h - 45 * mm, 28 * mm, 28 * mm, 5 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 17)
        c.drawCentredString(14 * mm, h - 34.5 * mm, "RQ")
        c.setFillColor(colors.HexColor("#B8C6EA"))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(36 * mm, h - 27 * mm, "RESEARCHIQ")
        c.setFont("Helvetica", 9)
        c.drawString(36 * mm, h - 33 * mm, "Advanced AI Research Assistant")

        c.setFillColor(BLUE)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(0, h - 83 * mm, "PROJECT GUIDE  |  VERSION 5.0")
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 32)
        c.drawString(0, h - 101 * mm, "ResearchIQ")
        c.setFont("Helvetica-Bold", 21)
        c.drawString(0, h - 113 * mm, "Understand papers.")
        c.drawString(0, h - 123 * mm, "Compare evidence.")
        c.drawString(0, h - 133 * mm, "Verify every source.")
        c.setFillColor(colors.HexColor("#C4CEE2"))
        c.setFont("Helvetica", 11)
        c.drawString(0, h - 149 * mm, "A practical guide to using and extending the ResearchIQ platform.")

        # Simple research network illustration.
        center_x, center_y = w - 40 * mm, h - 184 * mm
        nodes = [(-34 * mm, 25 * mm), (30 * mm, 29 * mm), (-35 * mm, -25 * mm), (34 * mm, -22 * mm)]
        c.setStrokeColor(colors.HexColor("#7D98F5"))
        c.setLineWidth(1.2)
        for dx, dy in nodes:
            c.line(center_x, center_y, center_x + dx, center_y + dy)
            c.setFillColor(colors.HexColor("#1E2B51"))
            c.roundRect(center_x + dx - 12 * mm, center_y + dy - 8 * mm, 24 * mm, 16 * mm, 2 * mm, fill=1, stroke=1)
            c.setStrokeColor(colors.HexColor("#98AEFF"))
            for row, line_w in enumerate((16 * mm, 12 * mm, 14 * mm)):
                yy = center_y + dy + 3 * mm - row * 3 * mm
                c.line(center_x + dx - 8 * mm, yy, center_x + dx - 8 * mm + line_w, yy)
            c.setStrokeColor(colors.HexColor("#7D98F5"))
        c.setFillColor(BLUE)
        c.circle(center_x, center_y, 12 * mm, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(center_x, center_y - 1.5 * mm, "IQ")

        c.setFillColor(colors.HexColor("#AAB7D2"))
        c.setFont("Helvetica", 9)
        c.drawString(0, 8 * mm, "User guide  |  Architecture  |  Setup  |  Roadmap")
        c.restoreState()


class ArchitectureDiagram(Flowable):
    def __init__(self, width=170 * mm, height=75 * mm):
        super().__init__()
        self.width, self.height = width, height

    def draw(self):
        c = self.canv
        boxes = [
            (4, 47, 43, 20, "Streamlit UI", "login + pages"),
            (62, 47, 47, 20, "User workspace", "private PDFs"),
            (123, 47, 43, 20, "PDF pipeline", "extract + chunk"),
            (33, 8, 48, 20, "Local retrieval", "BGE + NumPy"),
            (96, 8, 52, 20, "Gemini", "grounded answer"),
        ]
        c.saveState()
        c.setStrokeColor(colors.HexColor("#8398C8"))
        c.setLineWidth(1.2)
        links = [((47, 57), (62, 57)), ((109, 57), (123, 57)), ((145, 47), (65, 28)), ((81, 18), (96, 18)), ((96, 18), (47, 47))]
        for (x1, y1), (x2, y2) in links:
            c.line(x1 * mm, y1 * mm, x2 * mm, y2 * mm)
        for x, y, bw, bh, title, subtitle in boxes:
            c.setFillColor(BLUE_LIGHT)
            c.setStrokeColor(colors.HexColor("#B9C8E8"))
            c.roundRect(x * mm, y * mm, bw * mm, bh * mm, 2 * mm, stroke=1, fill=1)
            c.setFillColor(INK)
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString((x + bw / 2) * mm, (y + 12) * mm, title)
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 7)
            c.drawCentredString((x + bw / 2) * mm, (y + 5) * mm, subtitle)
        c.restoreState()


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="BodyIQ", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.2,
    leading=13.3, textColor=INK, spaceAfter=5.3, alignment=TA_LEFT,
))
styles.add(ParagraphStyle(
    name="SmallIQ", parent=styles["BodyIQ"], fontSize=8, leading=10.5,
    textColor=MUTED, spaceAfter=3.5,
))
styles.add(ParagraphStyle(
    name="SectionTitle", parent=styles["Heading1"], fontName="Helvetica-Bold",
    fontSize=19, leading=23, textColor=NAVY, spaceBefore=5, spaceAfter=8,
    keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="SubTitleIQ", parent=styles["Heading2"], fontName="Helvetica-Bold",
    fontSize=12, leading=15, textColor=colors.HexColor("#304A89"),
    spaceBefore=9, spaceAfter=5, keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="MinorIQ", parent=styles["Heading3"], fontName="Helvetica-Bold",
    fontSize=10, leading=13, textColor=INK, spaceBefore=6, spaceAfter=3,
    keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="BulletIQ", parent=styles["BodyIQ"], leftIndent=12, firstLineIndent=-9,
    bulletIndent=0, spaceAfter=3.1,
))
styles.add(ParagraphStyle(
    name="TableHeadIQ", fontName="Helvetica-Bold", fontSize=8, leading=10,
    textColor=colors.white,
))
styles.add(ParagraphStyle(
    name="TableCellIQ", fontName="Helvetica", fontSize=7.7, leading=10.2,
    textColor=INK,
))
styles.add(ParagraphStyle(
    name="TOCIQ", fontName="Helvetica", fontSize=10, leading=16,
    leftIndent=8, textColor=INK,
))
styles.add(ParagraphStyle(
    name="CalloutIQ", fontName="Helvetica-Bold", fontSize=9, leading=13,
    textColor=colors.HexColor("#20345E"), backColor=BLUE_LIGHT,
    borderColor=colors.HexColor("#C9D6F4"), borderWidth=.6,
    borderPadding=8, spaceBefore=4, spaceAfter=9,
))
styles.add(ParagraphStyle(
    name="CodeIQ", fontName="Courier", fontSize=7.5, leading=10,
    textColor=INK, backColor=colors.HexColor("#F1F4FA"),
    borderColor=LINE, borderWidth=.5, borderPadding=7,
))


def P(text: str, style="BodyIQ") -> Paragraph:
    return Paragraph(text, styles[style])


def bullet(text: str) -> Paragraph:
    return Paragraph("- " + text, styles["BulletIQ"])


def heading(text: str):
    return P(text, "SectionTitle")


def sub(text: str):
    return P(text, "SubTitleIQ")


def table(rows, widths, header=True, repeatRows=1):
    cooked = []
    for row_index, row in enumerate(rows):
        style_name = "TableHeadIQ" if header and row_index == 0 else "TableCellIQ"
        cooked.append([item if isinstance(item, Flowable) else P(str(item), style_name) for item in row])
    result = Table(cooked, colWidths=widths, repeatRows=repeatRows if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), .35, LINE),
    ]
    if header:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), NAVY_2))
        commands.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FD")]))
    else:
        commands.append(("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7F9FD")))
    result.setStyle(TableStyle(commands))
    return result


class ProjectTOC(TableOfContents):
    def __init__(self):
        super().__init__()
        self.levelStyles = [styles["TOCIQ"]]


def build_story():
    story = [CoverArt(), PageBreak()]

    story += [P("Contents", "SectionTitle"), Spacer(1, 2 * mm)]
    toc = ProjectTOC()
    story.append(toc)
    story.append(PageBreak())

    story += [heading("1. Project overview"),
              P("ResearchIQ is a multi-user research-paper workspace. A user uploads PDFs, indexes their extractable text locally, and asks questions that are answered from retrieved passages. Version 5.0 adds cross-paper comparison and a citation evidence view to the existing assistant and workspace features."),
              P("The platform is designed for students and researchers who need to organize a personal paper library, ask grounded questions, compare findings across a chosen set of papers, and inspect the source passages used by an answer."),
              P("The core approach is retrieval-augmented generation (RAG): the system retrieves relevant text from the user’s documents first, then provides that evidence to Gemini for answer synthesis. This constrains the model’s response to the selected context; it does not guarantee that every generated claim is perfectly supported, so citation review remains important.", "CalloutIQ"),
              sub("What the project provides"),
              bullet("Private registration and sign-in with per-user document and history isolation."),
              bullet("PDF upload, text extraction, page-aware chunking, local embeddings, and semantic retrieval."),
              bullet("AI question answering, saved question history, paper comparison, citation evidence, and workspace analytics."),
              bullet("A Streamlit interface with dashboard navigation and dark/light appearance settings."),
              heading("2. What users can do"),
              table([
                  ["Area", "User value", "What happens"],
                  ["Home", "See workspace status", "Shows paper, indexed-chunk, question, and pending-indexing counts, plus shortcuts."],
                  ["My Papers", "Manage a private library", "Upload PDFs, index new files, view indexing state, ask about a paper, or delete it."],
                  ["AI Assistant", "Ask questions about uploaded research", "Retrieves top matching passages and asks Gemini to answer with filename/page citations."],
                  ["Multi-Paper Comparison", "Compare a selected set of papers", "Retrieves separately within each selected paper and generates a structured or custom comparison."],
                  ["Citation Evidence", "Inspect supporting sources", "Displays source passages and opens the original PDF with the cited page fragment."],
                  ["Recent Questions", "Review saved work", "Searches, reopens, and deletes saved questions and answers."],
                  ["Insights", "Understand activity", "Charts papers/chunks and cited-source counts from the current user’s workspace."],
              ], [34 * mm, 52 * mm, 86 * mm]),
              PageBreak()]

    story += [heading("3. Getting started"),
              sub("Run ResearchIQ locally"),
              P("The repository’s documented Windows PowerShell setup uses Python 3, a virtual environment, and the pinned requirements file. The application entry point is <font name='Courier'>app.py</font>."),
              Preformatted("python -m venv .venv\n.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt\nCopy-Item .env.example .env\n# Add GOOGLE_API_KEY to .env, then run:\n.\\.venv\\Scripts\\python.exe -m streamlit run app.py", styles["CodeIQ"]),
              P("The first production indexing run downloads the configured ONNX embedding model from Hugging Face (about 33 MB, according to the README). Subsequent embedding and retrieval are local. Gemini answer generation still needs network access and a valid GOOGLE_API_KEY."),
              sub("First session workflow"),
              bullet("Create an account using a name, email, and password, then sign in."),
              bullet("Open My Papers, upload one or more text-based PDFs, and index the unindexed files."),
              bullet("Open AI Assistant and ask a question. Review the answer and source references."),
              bullet("To compare papers, open Multi-Paper Comparison, select at least two indexed PDFs, then run Automatic comparison or enter a custom question."),
              bullet("Open a citation from the evidence controls to inspect the extracted passage and original PDF at its cited page."),
              bullet("Use Recent Questions to search and revisit saved answers. Use the profile menu for appearance and sign-out."),
              P("Scanned/image-only PDFs may have no extractable text. The current pipeline warns about such files; OCR is not part of the implemented pipeline.", "CalloutIQ"),
              heading("4. Main user workflows"),
              sub("PDF ingestion and indexing"),
              P("Uploads are sanitized and saved in the signed-in user’s papers directory. The parser extracts text per page with pypdf. Each non-empty page is split into overlapping text chunks, preserving the page number and filename. The configured splitter uses 1,500-character chunks with 180-character overlap."),
              P("The local BGE ONNX model creates one 384-dimensional vector per chunk. The application stores chunk metadata and a NumPy float32 vector matrix in a per-user pickle index. A cache signature based on the user’s PDF names, file sizes, modification times, and embedding model helps avoid unnecessary reloads."),
              sub("Question answering"),
              P("For each question, ResearchIQ embeds the query, calculates cosine similarity against that user’s vectors, and selects up to five chunks. It builds a context containing source filename, display page number, and passage text, then sends the question and context to Gemini. The prompt explicitly directs the model to use only supplied evidence and say when evidence is insufficient. The answer and source metadata are saved in SQLite."),
              sub("Multi-paper comparison"),
              P("Comparison uses the same user-specific index and filters retrieval to the selected indexed filenames. Retrieval runs per selected paper so one paper does not crowd out all the others. Automatic comparison requests evidence for objectives, problems, methods, algorithms, datasets, results, findings, limitations, and future work. Custom questions use the same selected-paper restriction. Results include source/page references and can be downloaded as a generated PDF."),
              P("The comparison service saves the resulting report as a history entry. It does not re-upload or re-index files for each question. Automatic comparison currently retrieves up to four chunks per paper; custom comparison retrieves up to five per paper."),
              PageBreak()]

    story += [heading("5. System architecture"),
              P("ResearchIQ is a single-process Streamlit application with modular Python packages. It does not currently use a hosted vector database. NumPy performs local similarity scoring over each user’s serialized index."),
              ArchitectureDiagram(),
              P("Data flow: browser UI -> authenticated page -> per-user PDF/index access -> local retrieval -> evidence context -> Gemini -> answer and source history. The comparison workflow adds a selected-filename filter before retrieval. The evidence viewer reads the original PDF from the same user-scoped papers directory."),
              sub("Repository map"),
              table([
                  ["Path", "Responsibility"],
                  ["app.py", "Streamlit configuration, authentication gate, sidebar navigation, theme loading, and page routing."],
                  ["ui/auth.py", "SQLite schema and queries, PBKDF2 password hashing, login/registration, and private question history."],
                  ["ui/data.py", "Filename safety, PDF extraction, chunking, embedding, per-user index persistence, retrieval, citations, and paper operations."],
                  ["ui/pages.py", "Auth, dashboard, paper library, assistant, comparison, evidence viewer, history, and analytics page rendering."],
                  ["ui/components.py", "Reusable HTML builders for headers, status cards, citations, callouts, and branding."],
                  ["ui/theme.py and assets/style.css", "Dark/light design tokens, application layout, and component styling."],
                  ["src/llm_generator.py", "Gemini model configuration, grounded system prompt, answer call, and model error handling."],
                  ["src/comparison.py", "Selected-paper retrieval orchestration, comparison prompting, persistence, and PDF report generation."],
                  ["tests/", "Authentication, data isolation, retrieval, comparison, report generation, and Streamlit page smoke tests."],
              ], [48 * mm, 124 * mm]),
              heading("6. Technologies and how they are used"),
              table([
                  ["Technology", "Use in ResearchIQ"],
                  ["Python", "Application logic, data handling, and integration between UI, retrieval, and LLM layers."],
                  ["Streamlit 1.65", "Interactive multi-page UI, forms, file uploads, session state, navigation, charts, and download controls."],
                  ["SQLite", "User records and saved question/answer history. SQL statements are parameterized and owner-scoped."],
                  ["PBKDF2-HMAC-SHA256", "Password hashing with a random salt and 200,000 iterations; plain-text passwords are not stored."],
                  ["pypdf", "Extracts page text from uploaded PDFs and inspects/opens original PDF pages."],
                  ["LangChain text splitters", "Splits extracted page text into overlapping chunks for retrieval."],
                  ["ONNX Runtime + tokenizers", "Runs local BGE-small embeddings on CPU; embedding calls do not use a hosted embedding API."],
                  ["NumPy", "Stores vectors and computes cosine-similarity scores for local retrieval."],
                  ["Hugging Face Hub", "Downloads and caches the configured ONNX model files on first use."],
                  ["LangChain Google GenAI", "Calls the configured Gemini model to synthesize grounded answers."],
                  ["Altair + pandas", "Builds workspace analytics charts from user-specific counts."],
                  ["CSS + Streamlit HTML", "Styles the ResearchIQ brand, dark/light themes, custom layout, and evidence presentation."],
              ], [52 * mm, 120 * mm]),
              PageBreak()]

    story += [heading("7. Retrieval and answer grounding"),
              sub("Chunk and vector model"),
              P("The current defaults are <font name='Courier'>Qdrant/bge-small-en-v1.5-onnx-q</font>, 384 dimensions, a maximum sequence length of 512 tokens, 1,500 characters per chunk, 180 characters of overlap, and top-5 retrieval for ordinary assistant questions. Despite the model repository name containing 'Qdrant', ResearchIQ does not run a Qdrant server; its vector storage is the local NumPy matrix persisted with pickle."),
              sub("Citation structure"),
              P("Chunk metadata retains the PDF filename, zero-based page index, and chunk index. UI citations convert the page index to a human-readable one-based page. Source aggregation groups passages by filename/page, allowing the evidence panel to show the actual extracted text associated with that page. The original PDF is read only from the current user’s safe paper path."),
              sub("Quality boundaries"),
              bullet("Similarity retrieval can miss relevant content if the query wording differs from the paper or the relevant passage is outside the selected top-k chunks."),
              bullet("The LLM prompt asks for inline filename/page citations, but generated language can still misstate or imperfectly attach claims to evidence. Users should inspect citation evidence for important claims."),
              bullet("The app does not currently rerank candidates, use a dedicated vector database, extract tables/figures robustly, or run OCR on scanned pages."),
              bullet("The evidence panel displays extracted passage text separately. Exact text-region highlighting inside a PDF is not implemented."),
              bullet("The page viewer uses the original PDF bytes with a browser PDF page fragment. How inline PDF rendering behaves can vary by browser."),
              heading("8. User isolation and security"),
              table([
                  ["Control", "Current implementation"],
                  ["Authentication", "Registration validates email and password; login checks a salted PBKDF2-HMAC-SHA256 hash."],
                  ["User ownership", "Each user has a UUID-based directory for PDFs and a separate vector index. Retrieval and paper paths require the user ID."],
                  ["Path safety", "Uploaded filenames are sanitized; path separators and traversal patterns are rejected; resolved paths are checked against the user’s papers directory."],
                  ["Database access", "SQLite queries are parameterized. Question reads, updates, and deletes include the owner user_id."],
                  ["Model secret", "GOOGLE_API_KEY is read from the environment or .env file. It should not be committed to source control."],
                  ["Logout", "Logout clears the authenticated user and transient session state and returns the UI to the sign-in gate."],
              ], [42 * mm, 130 * mm]),
              P("Current safeguards provide application-level user isolation. The repository does not implement encryption-at-rest for PDFs/index files, email verification, multi-factor authentication, or an administrative access-control model. Deployment storage permissions and backups remain operator responsibilities.", "CalloutIQ"),
              PageBreak()]

    story += [heading("9. Local setup and deployment"),
              sub("Configuration"),
              bullet("Install pinned dependencies from requirements.txt in a virtual environment."),
              bullet("Create a local .env from .env.example and set GOOGLE_API_KEY. Never place a real key in a committed file."),
              bullet("Use RESEARCHIQ_DATA_DIR to select the data root when a non-default location is needed."),
              bullet("Use RESEARCHIQ_EMBEDDER=hashing for deterministic offline tests; the normal default is the local ONNX embedder."),
              sub("Render deployment"),
              P("The README specifies the project root as the build context, installs with pip install -r requirements.txt, and starts Streamlit on the platform-provided port and 0.0.0.0. Set GOOGLE_API_KEY in the host’s environment settings. The README warns that a free-tier disk may be ephemeral; attach persistent storage for durable PDFs and per-user indexes."),
              sub("Operational checks"),
              bullet("Confirm the data directory is writable and persistent before accepting real uploads."),
              bullet("Monitor Gemini API availability, model quotas, latency, and API-key rotation."),
              bullet("Back up SQLite, uploaded PDFs, and the serialized per-user indexes together."),
              bullet("Treat user PDFs and index pickle files as private application data; restrict filesystem and backup access."),
              heading("10. Test and evaluation approach"),
              P("The repository includes pytest fixtures that isolate data in a temporary folder and use a deterministic hashing embedder so tests can run offline. Coverage currently exercises account creation/login, password storage, history isolation, PDF path safety, indexing, retrieval ranking, deleting indexed files, per-user isolation, selected-paper comparison, automatic comparisons with multiple files, generated report PDF validity, and authenticated Streamlit page smoke tests."),
              P("The evaluation folder includes a precision-at-5 and LLM-judge workflow. It is separate from the regular unit tests and may require its own model/API setup. Unit tests that mock Gemini validate application flow, not the factual quality of live model responses."),
              sub("Useful validation scenarios"),
              bullet("Upload text PDFs with known facts and confirm retrieved passages and page numbers."),
              bullet("Use two and three papers with distinct topics, then verify no unselected paper appears in comparison evidence."),
              bullet("Test missing key, unreadable/scanned PDF, corrupt PDF, duplicate filenames, and an empty index."),
              bullet("Test account A cannot retrieve or open account B’s paper, including by guessed filename."),
              bullet("Inspect report pagination and source list with long comparison answers."),
              heading("11. Known limitations"),
              table([
                  ["Limitation", "Effect", "Current behavior"],
                  ["Scanned PDFs", "No embedded text means no semantic indexing.", "Warns that no extractable text was found; OCR is not implemented."],
                  ["Context size and top-k", "Long papers or broad prompts may omit evidence.", "Uses bounded chunk retrieval; comparison retrieves a fixed per-paper number of chunks."],
                  ["Citation precision", "Model-generated claims can be imperfectly supported.", "Provides filename/page and passage inspection; human verification is still needed."],
                  ["PDF highlighting", "No exact text boxes are recorded for chunks.", "Shows extracted passage beside original page; no in-PDF text highlight."],
                  ["Model/API dependency", "Answering and comparison need external Gemini access.", "Missing key or API errors are surfaced in the UI."],
                  ["Local serialization", "Index is a pickle file and not designed for hostile modification.", "Keep data-directory access restricted and back up securely."],
                  ["Storage persistence", "Ephemeral deployment disks can lose PDFs and indexes.", "Attach a persistent disk and back up SQLite and user directories."],
              ], [36 * mm, 61 * mm, 75 * mm]),
              PageBreak()]

    story += [heading("12. Future enhancement roadmap"),
              P("These are proposed improvements, not current features. The order favors evidence quality and operational durability before broader research workflows."),
              table([
                  ["Priority", "Enhancement", "Benefit / implementation direction"],
                  ["1 - High", "OCR for scanned PDFs", "Add an opt-in OCR pipeline, retain page provenance, expose OCR confidence, and allow users to reprocess selected files."],
                  ["1 - High", "Citation-to-claim validation", "Have generation return structured claims and evidence IDs, validate each ID against retrieved chunks, and flag claims without support."],
                  ["1 - High", "PDF evidence highlighting", "Capture layout coordinates during extraction and render page overlays. Keep passage text fallback when coordinates are unreliable."],
                  ["1 - High", "Durable storage and backups", "Move from ephemeral local storage to managed persistent/object storage, add scheduled backup/restore checks, and document retention."],
                  ["2 - Medium", "Hybrid retrieval and reranking", "Combine lexical/BM25 and vector retrieval, then rerank candidates before composing a context."],
                  ["2 - Medium", "Structured comparison matrix", "Return validated category-by-paper cells with citations, missing-data markers, and exportable CSV/PDF."],
                  ["2 - Medium", "Paper metadata extraction", "Extract title, authors, year, venue, abstract, and DOI with provenance and an editable review step."],
                  ["2 - Medium", "Better indexing lifecycle", "Track file hashes and model versions, support incremental re-indexing, and avoid rebuilding unchanged PDFs."],
                  ["3 - Later", "Collections and tags", "Let users group papers into projects, add tags, and compare within a collection."],
                  ["3 - Later", "Saved comparison workspace", "Persist comparison selections, prompts, reports, and evidence links as first-class user-owned objects."],
                  ["3 - Later", "Collaboration and sharing", "Introduce explicit project membership and access controls before enabling any sharing."],
                  ["3 - Later", "Monitoring and governance", "Add structured logs, latency/cost metrics, quotas, data-retention controls, and operational alerting."],
              ], [23 * mm, 46 * mm, 103 * mm]),
              sub("Recommended next milestone"),
              P("Improve evidence trust first: add structured claim-to-chunk references and citation validation, then add OCR and page-coordinate extraction. This makes comparison output more auditable and lays the groundwork for accurate in-PDF highlights before expanding collaboration or advanced analytics."),
              heading("13. Glossary"),
              table([
                  ["Term", "Meaning in this project"],
                  ["RAG", "Retrieval-augmented generation: retrieve user-document passages, then generate an answer from that evidence."],
                  ["Chunk", "A page-derived text segment embedded and searched as a retrieval unit."],
                  ["Embedding", "A numeric vector representing text meaning for similarity search."],
                  ["Top-k", "The maximum number of highest-scoring chunks returned for a query."],
                  ["Evidence passage", "Extracted text from a retrieved chunk, grouped with its source filename and PDF page."],
                  ["Index", "Per-user collection of chunk metadata and its vector matrix, persisted locally as a pickle file."],
                  ["ONNX", "A model execution format used here to run the embedding model locally."],
                  ["PBKDF2", "A password-based key derivation function used to make password hashes costly to brute-force."],
              ], [42 * mm, 130 * mm]),
              heading("14. Project file quick reference"),
              P("Use this map when debugging or extending the application:"),
              bullet("Authentication or saved history: ui/auth.py."),
              bullet("PDF parsing, chunking, vector persistence, retrieval, citations: ui/data.py."),
              bullet("Gemini prompt/model call: src/llm_generator.py."),
              bullet("Paper comparison and comparison PDF: src/comparison.py."),
              bullet("Rendered views and user interactions: ui/pages.py."),
              bullet("App gate, route allow-list, sidebar and logout: app.py."),
              bullet("Theme settings and UI polish: ui/theme.py and assets/style.css."),
              bullet("Regression coverage: tests/test_auth.py, tests/test_data.py, tests/test_comparison.py, and tests/test_ui.py."),
              Spacer(1, 4 * mm),
              P("This guide describes the implementation present in the ResearchIQ repository when the document was generated. Proposed roadmap items are clearly labeled as future work.", "SmallIQ")]
    return story, toc


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = GuideDoc(str(OUTPUT))
    story, toc = build_story()
    doc.toc = toc
    doc.multiBuild(story)
    print(OUTPUT)


if __name__ == "__main__":
    main()
