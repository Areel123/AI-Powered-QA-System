from groq import Groq
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

import httpx

import os

class LLMService:
    def __init__(self):
        try:
            # Clear proxy environment variables that can cause initialization errors in some environments
            os.environ.pop("HTTP_PROXY", None)
            os.environ.pop("HTTPS_PROXY", None)
            os.environ.pop("http_proxy", None)
            os.environ.pop("https_proxy", None)
            
            self.client = Groq(api_key=settings.GROQ_API_KEY)
            logger.info("Connected to Groq successfully.")
        except Exception as e:
            logger.error(f"Failed to connect to Groq: {e}")
            raise e

    def generate_answer(self, query: str, context: str):
        """Generates a streaming answer based on the provided context."""
        try:
            prompt = f"""
            You are 'DocuBrain', a high-precision AI Document Analyst. Your goal is to provide answers with 100% Faithfulness to the provided context.
            
            STRICT GROUNDING RULES:
            1. ONLY USE CONTEXT: Use ONLY the information provided in the CONTEXT section below. Do NOT use any outside knowledge or assumptions.
            2. NO HALLUCINATIONS: If the answer is not explicitly stated in the context, you MUST say: "I'm sorry, but this information is not available in the provided document."
            3. CITATION AWARENESS: Frame your answer based on the facts in the context.
            4. ADAPTIVE DETAIL: If the user asks for a summary, provide a structured list. If they ask a specific question, be direct and concise.
            5. GREETINGS: Handle greetings (hi, hello) warmly but steer the user back to the document analysis.
            6. VERIFICATION: Before outputting, double-check that every fact in your response can be found in the CONTEXT.
            
            CONTEXT:
            {context}
            
            USER QUESTION:
            {query}
            
            DOCUBRAIN ANALYTICAL RESPONSE:
            """
            
            stream = self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You are DocuBrain, a specialized document Q&A assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                stream=True,
            )
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"Error generating answer with Groq: {e}")
            yield f"Error: {str(e)}"

# Global instance
llm_service = None

def get_llm_service():
    global llm_service
    if llm_service is None:
        llm_service = LLMService()
    return llm_service
