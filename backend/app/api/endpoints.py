from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from pydantic import BaseModel
from app.services.pdf_service import PDFService
from app.services.embedding_service import get_embedding_engine
from app.services.vector_store import get_vector_store
from app.services.llm_service import get_llm_service
import os
import shutil
import uuid

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class ChatRequest(BaseModel):
    question: str
    file_id: str = None  # Optional: to search only within a specific file

class ChatResponse(BaseModel):
    answer: str
    sources: list

import logging

logger = logging.getLogger(__name__)

async def process_and_index_pdf(file_id: str, file_path: str, filename: str):
    """Background task to extract, embed, and index PDF content."""
    logger.info(f"Starting background indexing for: {filename}")
    try:
        # 1. Extract Text
        text = PDFService.extract_text_from_pdf(file_path)
        logger.info(f"Extracted {len(text)} characters from {filename}")
        
        # 2. Chunk Text
        chunks = PDFService.chunk_text(text)
        logger.info(f"Split {filename} into {len(chunks)} chunks")
        
        if not chunks:
            logger.warning(f"No text extracted from {filename}")
            return

        # 3. Generate Embeddings
        logger.info(f"Generating embeddings for {filename}...")
        engine = get_embedding_engine()
        embeddings = engine.generate_embeddings(chunks)

        # 4. Prepare for Vector Store (Pinecone)
        vectors = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            vectors.append({
                "id": f"{file_id}_{i}",
                "values": embedding,
                "metadata": {
                    "filename": filename,
                    "text": chunk,
                    "file_id": file_id
                }
            })

        # 5. Upsert to Pinecone
        logger.info(f"Upserting {len(vectors)} vectors to Pinecone for {filename}...")
        store = get_vector_store()
        store.upsert_vectors(vectors)
        
        logger.info(f"Successfully indexed {filename}")

    except Exception as e:
        logger.error(f"Error processing {filename}: {str(e)}", exc_info=True)

@router.post("/upload")
async def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")

    try:
        # Save file locally
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Add to background tasks to avoid blocking the response
        background_tasks.add_task(process_and_index_pdf, file_id, file_path, file.filename)

        return {
            "filename": file.filename,
            "file_id": file_id,
            "message": "File uploaded successfully. Processing and indexing in progress..."
        }

    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Failed to upload PDF: {str(e)}")

class FeedbackRequest(BaseModel):
    question: str
    feedback: str # 'up' or 'down'

@router.post("/feedback")
async def store_feedback(request: FeedbackRequest):
    """Stores user feedback for a specific question."""
    try:
        feedback_entry = {
            "timestamp": time.time(),
            "question": request.question,
            "feedback": request.feedback
        }
        with open("user_feedback.jsonl", "a") as f:
            f.write(json.dumps(feedback_entry) + "\n")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Error saving feedback: {e}")
        raise HTTPException(status_code=500, detail="Failed to save feedback")

from app.services.evaluator_service import get_evaluator

@router.get("/analytics")
async def get_analytics():
    """Aggregates metrics from JSONL files for the Admin Dashboard."""
    metrics_list = []
    try:
        if os.path.exists("rag_metrics.jsonl"):
            with open("rag_metrics.jsonl", "r") as f:
                for line in f:
                    metrics_list.append(json.loads(line))
        
        # Take last 50 entries for the dashboard
        recent_metrics = metrics_list[-50:]
        
        # Calculate overall averages
        if metrics_list:
            avg_latency = sum(m['metrics']['search_latency_sec'] + m['metrics']['embed_latency_sec'] for m in metrics_list) / len(metrics_list)
            avg_score = sum(m['metrics']['avg_similarity_score'] for m in metrics_list) / len(metrics_list)
            # Averages for automated evaluation if they exist
            eval_list = [m.get('evaluation', {}) for m in metrics_list if 'evaluation' in m]
            avg_faith = sum(e.get('faithfulness', 0) for e in eval_list) / len(eval_list) if eval_list else 0
            avg_rel = sum(e.get('relevance', 0) for e in eval_list) / len(eval_list) if eval_list else 0
        else:
            avg_latency = avg_score = avg_faith = avg_rel = 0

        return {
            "summary": {
                "total_queries": len(metrics_list),
                "avg_total_latency": round(avg_latency, 3),
                "avg_similarity": round(avg_score, 3),
                "avg_faithfulness": round(avg_faith, 2),
                "avg_relevance": round(avg_rel, 2)
            },
            "recent_data": recent_metrics
        }
    except Exception as e:
        logger.error(f"Analytics error: {e}")
        return {"error": str(e)}

@router.get("/documents")
async def list_documents():
    """Lists all uploaded documents from the uploads directory."""
    documents = []
    try:
        for filename in os.listdir(UPLOAD_DIR):
            if filename.endswith(".pdf"):
                # Format: {file_id}_{original_name}
                parts = filename.split("_", 1)
                if len(parts) == 2:
                    documents.append({
                        "file_id": parts[0],
                        "filename": parts[1]
                    })
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
    return documents

from fastapi.responses import StreamingResponse

import time
import json

@router.post("/chat")
async def chat_with_document(request: ChatRequest):
    start_time = time.time()
    try:
        # 1. Embed Question
        embed_start = time.time()
        engine = get_embedding_engine()
        query_vector = engine.generate_embeddings([request.question])[0]
        embed_time = time.time() - embed_start

        # 2. Search Pinecone
        search_start = time.time()
        store = get_vector_store()
        
        filter_dict = None
        if request.file_id and request.file_id != "all":
            filter_dict = {"file_id": request.file_id}
            
        matches = store.query_similar(query_vector, top_k=15, filter_dict=filter_dict)
        search_time = time.time() - search_start

        # 3. Assemble Context & Collect Metrics
        context = ""
        sources = []
        avg_score = 0
        if matches:
            avg_score = sum([m['score'] for m in matches]) / len(matches)
            for match in matches:
                context += f"\n--- Source: {match['metadata'].get('filename')} ---\n"
                context += match['metadata'].get('text', '')
                sources.append(match['metadata'].get('filename'))

        # 4. Generate Answer with LLM (Streaming)
        llm = get_llm_service()
        
        # MLOps: Prepare audit data
        audit_entry = {
            "timestamp": time.time(),
            "question": request.question,
            "file_id": request.file_id,
            "metrics": {
                "embed_latency_sec": round(embed_time, 4),
                "search_latency_sec": round(search_time, 4),
                "avg_similarity_score": round(avg_score, 4),
                "total_chunks_retrieved": len(matches)
            },
            "sources": list(set(sources))
        }

        # Log metrics to console for immediate visibility
        logger.info(f"MLOps Metrics: {json.dumps(audit_entry['metrics'])}")

        # Save audit log to file (JSONL format)
        with open("rag_metrics.jsonl", "a") as f:
            f.write(json.dumps(audit_entry) + "\n")

        def stream_response():
            gen_start = time.time()
            full_answer = ""
            for chunk in llm.generate_answer(request.question, context):
                full_answer += chunk
                yield chunk
            
            gen_time = time.time() - gen_start
            logger.info(f"Generation Latency: {round(gen_time, 4)}s")

            # MLOps: Run Automated Evaluation (RAGAS) in background
            try:
                eval_engine = get_evaluator()
                eval_res = eval_engine.evaluate_rag(request.question, context, full_answer)
                
                # Update the audit log entry with evaluation results
                audit_entry["evaluation"] = eval_res
                audit_entry["metrics"]["gen_latency_sec"] = round(gen_time, 4)
                
                # Re-write or append the final detailed entry
                with open("rag_metrics.jsonl", "a") as f:
                    f.write(json.dumps(audit_entry) + "\n")
                logger.info(f"Auto-Eval: {json.dumps(eval_res)}")
            except Exception as e:
                logger.error(f"Post-chat evaluation failed: {e}")

        return StreamingResponse(stream_response(), media_type="text/plain")

    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")
