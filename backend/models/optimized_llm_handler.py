# models/optimized_llm_handler.py
from langchain_ollama import OllamaLLM, OllamaEmbeddings
from config.ultra_fast_settings import settings
import logging

logger = logging.getLogger(__name__)

# In optimized_llm_handler.py
class OptimizedLLMHandler:
    def __init__(self):
        self.llm = OllamaLLM(
            model="phi3:mini",  # 3.8B param (faster than full phi3)
            temperature=0.3,
            top_k=10,  # Faster sampling
            num_ctx=1024,  # Reduced context window
            num_thread=8,  # Match CPU cores
            repeat_penalty=1.1,
            
        )
        self.embeddings = OllamaEmbeddings(model="all-minilm")

optimized_llm_handler = OptimizedLLMHandler()