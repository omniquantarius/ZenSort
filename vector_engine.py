import math
import requests

def get_embedding(text: str, model_name: str) -> list[float]:
    """Get the embedding vector for a given text from Ollama."""
    if not text.strip():
        return []
        
    url = "http://localhost:11434/api/embeddings"
    payload = {
        "model": model_name,
        "prompt": text
    }
    try:
        response = requests.post(url, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data.get("embedding", [])
    except Exception as e:
        print(f"Failed to get embedding from {model_name}: {e}")
        return []

def cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    """Compute the cosine similarity between two vectors."""
    if not vec1 or not vec2 or len(vec1) != len(vec2):
        return 0.0
    
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    norm_a = math.sqrt(sum(a * a for a in vec1))
    norm_b = math.sqrt(sum(b * b for b in vec2))
    
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
        
    return dot_product / (norm_a * norm_b)
