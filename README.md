# DocuBrain: AI-Powered Document Q&A with MLOps

DocuBrain is a production-ready Retrieval-Augmented Generation (RAG) system that allows users to upload PDF documents and interact with them through an intelligent chat interface. It features a complete MLOps lifecycle, including automated evaluation, performance monitoring, and human feedback loops.

![Architecture](https://img.shields.io/badge/Architecture-RAG-blue)
![Backend](https://img.shields.io/badge/Backend-FastAPI-green)
![Frontend](https://img.shields.io/badge/Frontend-VanillaJS_|_CSS-orange)
![MLOps](https://img.shields.io/badge/MLOps-RAGAS_|_Audit_Logs-red)

## 🚀 Key Features

- **High-Precision RAG**: Combines Sentence-Transformers for semantic embeddings and Pinecone for vector storage.
- **Streaming UI**: Real-time response generation using Groq's Llama-3.3-70B model.
- **Automated Evaluation (RAGAS)**: A "Judge LLM" automatically scores every response for *Faithfulness* and *Relevance*.
- **Admin Dashboard**: Visualize system performance, latency trends, and quality metrics in real-time.
- **Document Persistence**: Multi-document support with persistent storage and metadata filtering.
- **MLOps Audit Trail**: Comprehensive logging of retrieval latency, generation time, and similarity scores.
- **Human Feedback**: Integrated thumbs-up/down mechanism to collect user evaluation data.

## 🛠️ Tech Stack

- **LLM**: Groq (Llama-3.3-70B-Versatile)
- **Vector DB**: Pinecone
- **Embeddings**: Sentence-Transformers (`all-MiniLM-L6-v2`)
- **Backend**: FastAPI (Python 3.10)
- **Frontend**: HTML5, Vanilla CSS, JavaScript (ES6+), Chart.js, Marked.js
- **Containerization**: Docker & Docker Compose

## 📦 Installation & Setup

### Prerequisites
- Docker & Docker Compose installed
- [Groq API Key](https://console.groq.com/)
- [Pinecone API Key](https://www.pinecone.io/)

### Configuration
1. Clone the repository.
2. Create a `.env` file in the `backend/` directory:
   ```env
   GROQ_API_KEY=your_groq_key
   PINECONE_API_KEY=your_pinecone_key
   PINECONE_INDEX_NAME=ai-document
   EMBEDDING_MODEL_NAME=all-MiniLM-L6-v2
   ```

### Running with Docker
```bash
docker-compose up --build
```
- **Chat App**: [http://localhost:8080](http://localhost:8080)
- **Admin Dashboard**: [http://localhost:8080/admin.html](http://localhost:8080/admin.html)
- **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)

## 📈 MLOps Lifecycle

DocuBrain is designed with the full MLOps lifecycle in mind:

1.  **Ingestion**: PDFs are parsed, chunked, and embedded into Pinecone with metadata.
2.  **Monitoring**: Every query tracks `embed_latency`, `search_latency`, and `similarity_score`.
3.  **Evaluation**: Responses are graded using an automated LLM-based evaluator (Faithfulness/Relevance).
4.  **Feedback**: User ratings are collected and stored for model tuning and prompt engineering.
5.  **Analytics**: Performance trends are visualized on the Admin Dashboard for continuous optimization.

## 📝 License
This project is licensed under the MIT License.
