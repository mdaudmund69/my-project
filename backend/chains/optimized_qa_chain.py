# chains/optimized_qa_chain.py
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from models.optimized_llm_handler import optimized_llm_handler
from config.ultra_fast_settings import settings
from functools import lru_cache
from typing import Dict
import time
import logging
logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """
As a Pakistani legal expert, provide a concise yet comprehensive analysis of:
{question}

Context:
{context}

Key Requirements:
- Cite specific laws/sections
- Use precise legal terminology
- Highlight practical implications
- Maintain factual accuracy

Analysis:
"""

class UltraFastQAChain:
    def __init__(self):
        self.retriever = self._init_retriever()
        self.chain = self._init_chain()
        self._cache = {}
    
    def get_cached(self, query: str):
        """Get cached response if available"""
        return self._cache.get(query)
    
    def _cache_response(self, query: str, response: dict):
        """Cache response for future use"""
        self._cache[query] = response
        # Keep cache size manageable
        if len(self._cache) > 100:
            self._cache.pop(next(iter(self._cache)))
    
    def _init_retriever(self):
        from data_processing.ultra_fast_chroma import get_ultra_fast_chroma_connector
        retriever = get_ultra_fast_chroma_connector().get_ultra_fast_retriever(
            k=settings.RETRIEVAL_TOP_K
        )
        # Set score threshold separately if needed
        if hasattr(retriever, 'search_kwargs'):
            retriever.search_kwargs['score_threshold'] = 0.7
        return retriever

    def _init_chain(self):
        return RetrievalQA.from_chain_type(
            llm=optimized_llm_handler.llm,
            chain_type="stuff",
            retriever=self.retriever,
            chain_type_kwargs={
                "prompt": PromptTemplate(
                    template=PROMPT_TEMPLATE,
                    input_variables=["context", "question"],
                ),
                "verbose": False  # Disable logging for speed
            },
            return_source_documents=True
        )

    def query(self, question: str) -> dict:
        """Optimized query implementation with minimal latency"""
        try:
            start_time = time.perf_counter()
            
            if "pakistan" not in question.lower():
                question += " under Pakistani law"
            
            # Direct invocation without streaming for lower latency
            result = self.chain.invoke({"query": question})
            
            return {
                "answer": result["result"],
                "sources": self._process_sources(result["source_documents"]),
                "response_time": round(time.perf_counter() - start_time, 3)
            }
            
        except Exception as e:
            logger.error(f"Query failed: {str(e)}", exc_info=True)
            return {
                "error": "System response unavailable. Please try again later.",
                "response_time": round(time.perf_counter() - start_time, 3)
            }

    def _process_sources(self, docs) -> list:
        """Efficient source processing with minimal operations"""
        return [{
            'content': doc.page_content[:150] + '...',
            'citation': doc.metadata.get('source', 'Legal Reference')
        } for doc in docs[:1]]  # Return only top 1 most relevant source

@lru_cache(maxsize=100)
def cached_query(question: str) -> Dict:
    """Optimized cached query with LRU cache"""
    return ultra_fast_qa_chain.query(question)

ultra_fast_qa_chain = UltraFastQAChain()