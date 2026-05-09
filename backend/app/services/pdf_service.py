import fitz  # PyMuPDF
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class PDFService:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """Extracts all text from a PDF file."""
        text = ""
        try:
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text()
            doc.close()
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise e
        return text

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> List[str]:
        """Splits text into smaller chunks with overlap."""
        chunks = []
        if not text:
            return chunks
            
        # Basic chunking by characters (for production, token-based chunking is better)
        # But for this MVP, character-based with overlap is a good start
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start += (chunk_size - chunk_overlap)
            
        return chunks
