import psutil

def get_optimal_chunk_size():
    """
    Evaluates system RAM to determine a safe batch size for LLM inference.
    Prevents Context Window overflows and Out-Of-Memory system crashes.

    NOTE: The chunk size is constrained not only by RAM but also by the
    practical speed of local LLMs.  Small models (Mistral, Gemma, Phi3)
    struggle to generate structured JSON responses for large batches.
    Keeping chunks at 5-15 files ensures:
      - The model can complete each batch before timing out
      - JSON output quality stays high (less chance of hallucination)
    """
    try:
        # Get total physical memory in GB
        total_ram_gb = psutil.virtual_memory().total / (1024 ** 3)

        if total_ram_gb >= 32:
            return 15   # High-end: max 15 files to ensure JSON compliance
        elif total_ram_gb >= 16:
            return 10   # Standard dev machine
        elif total_ram_gb >= 8:
            return 8
        else:
            return 5    # Low-end systems: smaller batches for safety
    except Exception as e:
        print(f"Warning: Could not profile system RAM: {e}. Defaulting to 10.")
        return 10


def get_timeout_for_batch(batch_size):
    """
    Returns a reasonable HTTP timeout (in seconds) proportional to the
    number of files in the batch.  Local LLMs typically generate JSON at
    roughly 1-3 files per second for small models.

    Minimum 120s, maximum 900s (15 minutes).
    """
    # Base: 60s for overhead + ~15s per file as a conservative estimate
    timeout = 60 + (batch_size * 15)
    return max(120, min(timeout, 900))
