# data_processing/ultra_fast_chroma.py
import os
import logging
from typing import Dict, List, Optional
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from config.ultra_fast_settings import settings
import threading

logger = logging.getLogger(__name__)

class UltraFastChromaConnector:
    def __init__(self, collection_name: str = None):
        """Initialize ultra-fast ChromaDB connector"""
        self._validate_db_path()
        self.embeddings = self._initialize_fast_embeddings()
        self.vectorstore = self._initialize_vectorstore(
            collection_name or settings.COLLECTION_NAME
        )
        self._retriever_cache = {}
        self._lock = threading.Lock()

    def _validate_db_path(self):
        """Quick path validation"""
        if not os.path.exists(settings.CHROMA_DB_PATH):
            raise FileNotFoundError(f"ChromaDB not found: {settings.CHROMA_DB_PATH}")

    def _initialize_fast_embeddings(self):
        """Initialize fastest available embeddings"""
        try:
            # Try fastest models in order
            for model in [ "all-minilm"]:
                try:
                    embeddings = OllamaEmbeddings(model=model)
                    embeddings.embed_query("test")  # Quick validation
                    print(f"✅ Fast embeddings: {model}")
                    return embeddings
                except:
                    continue
            
            # Final fallback
            return OllamaEmbeddings(model=settings.EMBEDDING_MODEL)
            
        except Exception as e:
            raise RuntimeError(f"Embedding initialization failed: {str(e)}")

    def _initialize_vectorstore(self, collection_name: str):
        """Initialize vector store with speed optimizations"""
        try:
            return Chroma(
                persist_directory=settings.CHROMA_DB_PATH,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
        except Exception as e:
            raise RuntimeError(f"ChromaDB initialization failed: {str(e)}")

    def get_ultra_fast_retriever(self, k: int = 2):
        """Optimized retriever with pre-filtering"""
        cache_key = f"retriever_{k}"
        
        with self._lock:
            if cache_key in self._retriever_cache:
                return self._retriever_cache[cache_key]
        
        retriever = self.vectorstore.as_retriever(
            search_type="mmr",  # Better than pure similarity
            search_kwargs={
                "k": k,
                "filter": {"country": "pakistan"},  # Pre-filter docs
                "score_threshold": 0.7
            }
        )
        
        with self._lock:
            self._retriever_cache[cache_key] = retriever
        
        return retriever
    
    def get_fast_retriever(self, **kwargs):
        """Backward compatibility"""
        return self.get_ultra_fast_retriever(**kwargs)

# Factory function
def get_ultra_fast_chroma_connector(collection_name: str = None):
    """Factory for ultra-fast connector"""
    return UltraFastChromaConnector(collection_name)

# Singleton instance
ultra_fast_chroma_connector = UltraFastChromaConnector()