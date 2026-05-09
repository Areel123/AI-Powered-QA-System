from groq import Groq
from app.core.config import settings
import json
import logging
import re

logger = logging.getLogger(__name__)

class EvaluatorService:
    def __init__(self):
        try:
            self.client = Groq(api_key=settings.GROQ_API_KEY)
        except Exception as e:
            logger.error(f"Failed to connect evaluator to Groq: {e}")

    def evaluate_rag(self, question: str, context: str, answer: str):
        """
        Simplified RAGAS evaluation. 
        Returns scores for Faithfulness and Relevance (0.0 to 1.0).
        """
        try:
            prompt = f"""
            You are an expert MLOps Evaluator. Grade the following RAG (Retrieval-Augmented Generation) output.
            
            INPUTS:
            Question: {question}
            Context: {context}
            Answer: {answer}
            
            SCORING CRITERIA:
            1. Faithfulness: Is the answer derived ONLY from the context? (0.0 = Hallucination, 1.0 = Fully grounded)
            2. Relevance: Does the answer actually address the user's question? (0.0 = Irrelevant, 1.0 = Perfectly helpful)
            
            Return ONLY a JSON object like this:
            {{"faithfulness": 0.9, "relevance": 1.0, "reasoning": "short explanation"}}
            """
            
            completion = self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                response_format={ "type": "json_object" }
            )
            
            res = json.loads(completion.choices[0].message.content)
            return res
        except Exception as e:
            logger.error(f"Evaluation error: {e}")
            return {"faithfulness": 0.0, "relevance": 0.0, "reasoning": "Evaluation failed"}

evaluator = None

def get_evaluator():
    global evaluator
    if evaluator is None:
        evaluator = EvaluatorService()
    return evaluator
