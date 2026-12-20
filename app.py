
import streamlit as st
import sys
import csv
from pathlib import Path

# --------------------------------
# PROJECT CONFIGURATION
# --------------------------------

PROJECT_FOLDER = Path(__file__).resolve().parent
SRC_FOLDER = PROJECT_FOLDER / "src"

sys.path.append(str(SRC_FOLDER))

from rag_pipeline import answer_research_question

st.set_page_config(
    page_title="ResearchIQ",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------
# LOAD CUSTOM CSS
# --------------------------------

def load_css():

    css_file = PROJECT_FOLDER / "assets" / "style.css"

    if css_file.exists():

        with open(css_file, "r", encoding="utf-8") as file:

            st.markdown(
                f"<style>{file.read()}</style>",
                unsafe_allow_html=True
            )


load_css()


# --------------------------------
# EVALUATION DATA FUNCTIONS
# --------------------------------

def get_retrieval_precision():

    results_file = PROJECT_FOLDER / "evaluation_results.csv"

    if not results_file.exists():
        return None

    with open(results_file, "r", encoding="utf-8-sig") as file:

        rows = list(csv.DictReader(file))

    labels = [
        row.get("Is Relevant? (Yes/No)", "").strip().lower()
        for row in rows
    ]

    valid_labels = [
        label for label in labels
        if label in ["yes", "no"]
    ]

    if not valid_labels:
        return None

    precision = (
        valid_labels.count("yes") / len(valid_labels)
    ) * 100

    return precision


def get_answer_evaluation():

    results_file = PROJECT_FOLDER / "answer_evaluation_results.csv"

    if not results_file.exists():
        return None, None

    with open(results_file, "r", encoding="utf-8-sig") as file:

        rows = list(csv.DictReader(file))

    if not rows:
        return None, None

    try:

        correctness_scores = [
            float(row["Correctness Score (0-5)"])
            for row in rows
        ]

        faithfulness_scores = [
            float(row["Faithfulness Score (0-5)"])
            for row in rows
        ]

        correctness = (
            sum(correctness_scores) / len(correctness_scores)
        ) / 5 * 100

        faithfulness = (
            sum(faithfulness_scores) / len(faithfulness_scores)
        ) / 5 * 100

        return correctness, faithfulness

    except (ValueError, KeyError, ZeroDivisionError):

        return None, None


# --------------------------------
# SIDEBAR
# --------------------------------

with st.sidebar:

    st.markdown("# 📚 ResearchIQ")

    st.caption("AI-Powered Research Assistant")

    st.divider()

    st.markdown("### 🧭 Navigation")

    st.markdown("🏠 Home")
    st.markdown("📄 Research Papers")
    st.markdown("🤖 AI Assistant")
    st.markdown("📊 Research Insights")

    st.divider()

    st.markdown("### ✨ About ResearchIQ")

    st.write(
        "An intelligent platform to explore, "
        "analyze and understand research papers "
        "using AI technology."
    )

    st.divider()

    st.caption("ResearchIQ | Version 2.0")


# --------------------------------
# MAIN DASHBOARD
# --------------------------------

st.markdown("# Welcome to ResearchIQ 👋")

st.markdown(
    "### Your Intelligent Research Paper Analysis Workspace"
)

st.write(
    "Upload research papers, ask questions, "
    "and discover meaningful insights using AI."
)

st.divider()


# --------------------------------
# DASHBOARD CARDS
# --------------------------------

col1, col2, col3 = st.columns(3)

with col1:

    st.markdown(
        """
        <div style="
            background:linear-gradient(135deg,#25204b,#41246b);
            padding:22px;
            border-radius:15px;
            border:1px solid #7146a5;
        ">
            <h3 style="color:#c4b5fd;">📄 Research Papers</h3>
            <p style="color:white;">Upload and explore papers</p>
        </div>
        """,
        unsafe_allow_html=True
    )

with col2:

    st.markdown(
        """
        <div style="
            background:linear-gradient(135deg,#25204b,#41246b);
            padding:22px;
            border-radius:15px;
            border:1px solid #7146a5;
        ">
            <h3 style="color:#c4b5fd;">🤖 AI Assistant</h3>
            <p style="color:white;">Ask questions about papers</p>
        </div>
        """,
        unsafe_allow_html=True
    )

with col3:

    st.markdown(
        """
        <div style="
            background:linear-gradient(135deg,#25204b,#41246b);
            padding:22px;
            border-radius:15px;
            border:1px solid #7146a5;
        ">
            <h3 style="color:#c4b5fd;">📊 Smart Analysis</h3>
            <p style="color:white;">Get AI-generated insights</p>
        </div>
        """,
        unsafe_allow_html=True
    )

st.divider()


# --------------------------------
# PDF UPLOAD SECTION
# --------------------------------

st.markdown("## 📄 Upload Research Papers")

st.write(
    "Upload your research papers in PDF format "
    "to prepare them for analysis."
)

uploaded_files = st.file_uploader(
    "Choose PDF files",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:

    upload_folder = PROJECT_FOLDER / "uploaded_papers"

    upload_folder.mkdir(exist_ok=True)

    for uploaded_file in uploaded_files:

        save_path = upload_folder / uploaded_file.name

        with open(save_path, "wb") as file:

            file.write(uploaded_file.getbuffer())

    st.success(
        f"{len(uploaded_files)} PDF file(s) uploaded successfully!"
    )

    st.info(
        "PDF files are saved. To make newly uploaded papers "
        "searchable, the LangChain document processing and "
        "embedding pipeline must be run."
    )

    st.warning(
        "The current RAG index contains previously processed "
        "research papers. Newly uploaded PDFs are not automatically "
        "included yet."
    )

st.divider()


# --------------------------------
# AI QUESTION AND ANSWER SECTION
# --------------------------------

st.markdown("## 🤖 AI Research Assistant")

st.write(
    "Ask questions related to your processed research papers. "
    "ResearchIQ retrieves relevant information and generates "
    "answers using Gemini AI."
)

question = st.text_area(
    "Enter your research question:",
    placeholder="Example: What is Retrieval Augmented Generation?",
    height=120
)

if st.button("✨ Generate Answer", type="primary"):

    if question.strip():

        with st.spinner(
            "ResearchIQ is searching research papers and generating your answer..."
        ):

            try:

                result = answer_research_question(
                    question.strip()
                )

                st.success("Answer generated successfully!")

                st.markdown("### 📌 ResearchIQ Answer")

                st.markdown(result["answer"])

                st.markdown("### 📚 Research Paper Sources")

                unique_sources = {
                    (
                        source["source"],
                        source["page"]
                    )
                    for source in result["sources"]
                }

                if unique_sources:

                    for source, page in unique_sources:

                        try:
                            page_number = int(page) + 1
                        except (ValueError, TypeError):
                            page_number = page

                        st.markdown(
                            f"- 📄 **{Path(source).name}** "
                            f"— Page {page_number}"
                        )

                else:

                    st.info("No source information available.")

            except Exception as e:

                st.error(
                    f"Error generating answer: {str(e)}"
                )

    else:

        st.warning(
            "Please enter a research question."
        )

st.divider()


# --------------------------------
# RESEARCH INSIGHTS SECTION
# --------------------------------

st.markdown("## 📊 Research Insights")

st.write(
    "ResearchIQ uses processed research paper chunks "
    "to retrieve relevant information."
)

col1, col2 = st.columns(2)

with col1:

    st.metric(
        label="Processed Research Chunks",
        value="638"
    )

with col2:

    st.metric(
        label="Retrieved Chunks Per Question",
        value="5"
    )

st.divider()


# --------------------------------
# MODEL EVALUATION DASHBOARD
# --------------------------------

st.markdown("## 🎯 Model Evaluation Dashboard")

st.write(
    "Evaluation results based on retrieval relevance "
    "and LLM-as-a-judge answer quality assessment."
)

retrieval_precision = get_retrieval_precision()

correctness, faithfulness = get_answer_evaluation()

col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        label="Retrieval Precision@5",
        value=(
            f"{retrieval_precision:.1f}%"
            if retrieval_precision is not None
            else "Not Available"
        )
    )

with col2:

    st.metric(
        label="LLM-Judged Correctness",
        value=(
            f"{correctness:.1f}%"
            if correctness is not None
            else "Not Available"
        )
    )

with col3:

    st.metric(
        label="LLM-Judged Faithfulness",
        value=(
            f"{faithfulness:.1f}%"
            if faithfulness is not None
            else "Not Available"
        )
    )

st.divider()

st.markdown("### 📌 Evaluation Explanation")

st.write(
    "**Retrieval Precision@5:** Percentage of manually labelled "
    "relevant chunks among the retrieved chunks."
)

st.write(
    "**LLM-Judged Correctness:** Gemini evaluator's assessment "
    "of the factual correctness of generated answers."
)

st.write(
    "**LLM-Judged Faithfulness:** Gemini evaluator's assessment "
    "of whether generated answers remain faithful to retrieved context."
)

st.warning(
    "Correctness and faithfulness values are LLM-as-a-judge estimates "
    "based on five test questions. They are not independently verified "
    "accuracy measurements."
)

st.caption(
    "Evaluation values are loaded from evaluation_results.csv "
    "and answer_evaluation_results.csv."
)

st.divider()


# --------------------------------
# FOOTER
# --------------------------------

st.markdown(
    """
    <div style="text-align:center; padding:20px;">
        <h4 style="color:#c4b5fd;">📚 ResearchIQ</h4>
        <p style="color:#94a3b8;">
            RAG-Based Intelligent Research Paper Analysis
            and Comparative Insights System
        </p>
        <p style="color:#64748b;">
            Powered by AI | Built with Python, LangChain & Gemini
        </p>
    </div>
    """,
    unsafe_allow_html=True
)
