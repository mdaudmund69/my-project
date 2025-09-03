from pathlib import Path
# config/ultra_fast_settings.py
class UltraFastSettings:
    CHROMA_DB_PATH = r"C:\Users\hp\OneDrive\Desktop\DOCX\Data\chroma_db_multi_docs"
    COLLECTION_NAME = "legal_documents"
    
    # Model priority based on your installed models (fastest first)
    MODEL_NAMES = [
        "phi3:latest",          # Fastest option (2.2GB)
        "mistral:7b",           # Reliable fallback (4.4GB)
        "deepseek-r1:1.5b"      # Lightweight alternative (1.1GB)
    ]
    
    # Embedding models (fastest first)
    EMBEDDING_MODELS = [
        "mxbai-embed-large:latest",  # Best quality (669MB)
        "all-minilm:latest",         # Fastest (45MB)
        "nomic-embed-text:latest"    # Balanced (274MB)
    ]
    
    RETRIEVAL_TOP_K = 1  # Was 1
    RETRIEVAL_SCORE_THRESHOLD = 0.65  # Was 0.65
    TIMEOUT_SECONDS = 20  # Was 8
    # Performance settings
    CACHE_SIZE = 1000  # Optimal for fast responses
    NUM_THREADS = 10      # Optimal for your CPU
# Increase retrieval documents and adjust thresholds

settings = UltraFastSettings()