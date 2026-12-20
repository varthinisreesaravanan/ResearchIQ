# ResearchIQ
RAG-Based Intelligent Research Paper Analysis and Comparative Insights System

# 📚 ResearchIQ
### RAG-Based Intelligent Research Paper Analysis and Comparative Insights System

ResearchIQ is an AI-powered research paper analysis application that helps users understand research papers by asking questions and receiving context-based answers using Retrieval-Augmented Generation (RAG).

## 🚀 Project Overview

Research papers contain large amounts of information, making it difficult to quickly find specific details. ResearchIQ uses AI and semantic search to retrieve relevant information from research documents and generate understandable answers with source references.

## ✨ Key Features

- 📄 Research PDF document processing
- ✂️ Text extraction and chunking
- 🧠 Gemini-based text embeddings
- 🔍 Semantic search and document retrieval
- 🤖 AI-powered question answering
- 📚 Source references with PDF names and page numbers
- 📊 Research evaluation dashboard
- 🎨 Interactive Streamlit user interface

**Note:** The current version uses five preprocessed research papers. Newly uploaded PDFs can be saved through the interface, but are not automatically added to the RAG knowledge base yet.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming |
| Streamlit | Web application |
| LangChain | RAG pipeline |
| Google Gemini | AI answer generation |
| Gemini Embeddings | Text vectorization |
| InMemoryVectorStore | Vector storage and retrieval |
| PyPDFLoader | PDF text extraction |
| Joblib | Saving and loading embeddings |

## ⚙️ System Architecture

1. PDF Document Loading
2. Text Extraction
3. Text Chunking
4. Embedding Generation
5. Vector Database Creation
6. Semantic Retrieval
7. Gemini Answer Generation
8. Source Citation

## 📂 Project Structure

```text
ResearchIQ/
│
├── app.py
├── src/
│   ├── document_loader.py
│   ├── embedding_generator.py
│   ├── vector_database.py
│   ├── retriever.py
│   ├── llm_generator.py
│   ├── rag_pipeline.py
│   ├── evaluation.py
│   └── answer_evaluation.py
│
├── assets/
│   └── style.css
│
├── uploaded_papers/
├── models/
├── requirements.txt
├── evaluation_results.csv
├── answer_evaluation_results.csv
└── README.md
```

## 📊 Project Details

- Research papers processed: 5
- Total PDF pages: 109
- Text chunks generated: 638
- Embedding dimensions: 3072
- Retrieved chunks per question: 5

## 📈 Evaluation Results

| Metric | Result |
|---|---:|
| Retrieval Precision@5 | 80% |
| LLM-Judged Correctness | 100% |
| LLM-Judged Faithfulness | 100% |

*Note: Correctness and faithfulness are preliminary Gemini LLM-as-a-judge estimates based on five test questions, not independently verified accuracy measurements.*

## ▶️ Installation and Setup

**1. Clone the repository**

```bash
git clone https://github.com/varthinisreesaravanan/ResearchIQ.git
```

**2. Open the project folder**

```bash
cd ResearchIQ
```

**3. Create a virtual environment**

```bash
python -m venv .venv
```

**4. Activate the environment (Windows)**

```bash
.venv\Scripts\activate
```

**5. Install dependencies**

```bash
pip install -r requirements.txt
```

**6. Configure Google Gemini API**

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
```

Never upload your API key or `.env` file to GitHub.

**7. Run the application**

```bash
python -m streamlit run app.py
```

## 🎯 Future Enhancements

- Automatic processing of newly uploaded PDFs
- Multiple PDF question answering
- Research paper comparison
- Advanced research insights
- OCR support for scanned PDFs
- Improved evaluation and citation verification

## 👩‍💻 Author

**ResearchIQ – Academic Mini Project**

GitHub: https://github.com/varthinisreesaravanan

---

*Built with Python, LangChain, Streamlit and Google Gemini AI.*
