import json
import os
import requests
from collections import Counter
from difflib import SequenceMatcher
from vector_engine import get_embedding, cosine_similarity

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "phi3"

# ---------------------------------------------------------------------------
# Layer 1: Validation & Transparency
# ---------------------------------------------------------------------------

def validate_proposal(proposal, total_files):
    """
    Checks the proposal for quality issues and logs warnings.
    Returns a dict with validation metrics.
    """
    if not proposal:
        return {"valid": False, "reason": "Empty proposal"}

    folder_counts = Counter(p["proposed_folder"] for p in proposal)
    uncategorized_count = folder_counts.get("Uncategorized", 0)
    uncategorized_ratio = uncategorized_count / total_files if total_files > 0 else 0
    unique_folders = len(folder_counts)

    metrics = {
        "valid": True,
        "total_files": total_files,
        "categorized": total_files - uncategorized_count,
        "uncategorized": uncategorized_count,
        "uncategorized_ratio": uncategorized_ratio,
        "unique_folders": unique_folders,
        "folder_distribution": dict(folder_counts),
    }

    if uncategorized_ratio > 0.5:
        print(f"  [WARNING] {uncategorized_ratio:.0%} of files are 'Uncategorized' "
              f"({uncategorized_count}/{total_files}).")

    if unique_folders == 1 and total_files > 5:
        print(f"  [WARNING] All {total_files} files sorted into a single folder "
              f"'{list(folder_counts.keys())[0]}'.")

    return metrics


# ---------------------------------------------------------------------------
# Hybrid RAG Architecture Engine
# ---------------------------------------------------------------------------

def generate_proposal(files_info, model=DEFAULT_MODEL):
    """
    Two-Step Hybrid Architecture:
    1. Generative LLM invents a taxonomy list based on a sample of files.
    2. Embedding Model dynamically snaps every file to its closest subgenre vector.
    Yields NDJSON progress chunks.
    """
    if model == "mock":
        yield {"status": "processing", "batch": 1, "total": 1, "message": "Simulating..."}
        full_proposal = [{"original_path": f["path"], "filename": f["filename"], "proposed_folder": "Mock / Data"} for f in files_info]
        metrics = validate_proposal(full_proposal, len(files_info))
        yield {"status": "complete", "plan": full_proposal, "metrics": metrics}
        return

    # Phase 1: Taxonomy Generation
    yield {"status": "processing", "batch": 1, "total": 3, "message": "Phase 1: AI brainstorming taxonomy..."}
    
    # Provide a sampling of filenames so the LLM understands the domain
    sample_files = [f["filename"] for f in files_info[:30]]
    prompt = f"""You are an expert file organizer. I have a directory containing files like:
{sample_files}

Generate a concise list of 8 to 15 optimal 'Main Domain / Specific Topic' pairings to organize these files.
Crucially, do NOT group by generic file types (like 'Code / Source' or 'Documents / Personal'). Instead, identify the actual academic, professional, or contextual domain.
For example, for programming files, use 'Computer Science' as the main domain and specific fields as the topic (e.g., 'Computer Science / Algorithms & Data Structures', 'Computer Science / Artificial Intelligence (AI)').
Format EXACTLY as a JSON array of strings, like:
["Computer Science / Algorithms & Data Structures", "Finance / Tax Returns", "Design / 3D Modeling & Graphics", "Personal / Health Records"]
Do NOT output any markdown, explanations, or objects. ONLY a raw JSON array of strings."""

    try:
        response = requests.post(OLLAMA_URL, json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }, timeout=120)
        response.raise_for_status()
        output = response.json()["response"]
        categories = json.loads(output)
        if not isinstance(categories, list) or not categories:
            raise ValueError("Invalid taxonomy format")
        print(f"[TAXONOMY] AI generated {len(categories)} categories: {categories}")
    except Exception as e:
        print(f"[TAXONOMY] LLM Generation Failed ({e}). Using generic fallback taxonomy.")
        categories = [
            "Computer Science / Software Engineering", 
            "Computer Science / Algorithms & Data Structures",
            "Computer Science / Artificial Intelligence (AI)",
            "Computer Science / Networking",
            "Design / 3D Modeling & Graphics",
            "Business / Finance",
            "Personal / Documents", 
            "System / Archives & Backups",
            "Other / Uncategorized"
        ]

    # Phase 2: Embedding Generation for Taxonomy
    yield {"status": "processing", "batch": 2, "total": 3, "message": "Phase 2: Generating neural vectors..."}
    
    embedding_model = "embeddinggemma:300m"
    
    cat_vectors = {}
    for cat in categories:
        vec = get_embedding(cat, embedding_model)
        if vec:
            cat_vectors[cat] = vec
            
    if not cat_vectors:
        print(f"Warning: '{embedding_model}' failed or missing. Falling back to the generative model '{model}' for embeddings.")
        embedding_model = model
        for cat in categories:
            vec = get_embedding(cat, embedding_model)
            if vec:
                cat_vectors[cat] = vec

    if not cat_vectors:
         raise Exception("Could not generate any embeddings. Ensure an embedding model is available.")

    # Phase 3: File Sorting
    full_proposal = []
    total_files = len(files_info)
    
    for i, file in enumerate(files_info):
        # Update progress every 10% or at least a few times
        if total_files < 10 or i % max(1, total_files // 10) == 0:
            yield {"status": "processing", "batch": 3, "total": 3, "message": f"Phase 3: Sorting File {i+1} of {total_files}..."}
            
        # Combine filename and snippet for maximum context
        file_context = f"Filename: {file['filename']}\nContent: {file.get('snippet', '')}"
        
        f_vec = get_embedding(file_context, embedding_model)
        
        best_match = "Uncategorized"
        best_score = -1
        if f_vec:
            for cat, c_vec in cat_vectors.items():
                score = cosine_similarity(f_vec, c_vec)
                if score > best_score:
                    best_score = score
                    best_match = cat
                    
            # Threshold to prevent bad matches
            if best_score < 0.25:
                 best_match = "Uncategorized"
                 
        # Sanitize output folder
        best_match = best_match.strip().strip('"').strip("'")
        
        full_proposal.append({
            "original_path": file["path"],
            "filename": file["filename"],
            "proposed_folder": best_match
        })

    # Validation & Completion
    metrics = validate_proposal(full_proposal, total_files)
    print(f"\n[VALIDATION] Final proposal metrics:")
    print(f"  Categorized: {metrics['categorized']}")
    print(f"  Uncategorized: {metrics['uncategorized']}")
    print(f"  Unique folders: {metrics['unique_folders']}")

    yield {"status": "complete", "plan": full_proposal, "metrics": metrics}
