import os
from pathlib import Path
from datetime import datetime

def scan_directory(target_dir):
    """
    Safely scan the target directory and extract file metadata without following symlinks.
    """
    target_path = Path(target_dir).resolve()
    if not target_path.exists() or not target_path.is_dir():
        raise ValueError(f"Target directory {target_dir} does not exist or is not a directory.")

    files_info = []

    # Non-recursive scan of the immediate directory content
    for entry in os.scandir(target_path):
        if entry.is_file(follow_symlinks=False):
            stat = entry.stat(follow_symlinks=False)
            
            # Basic metadata extraction
            info = {
                "filename": entry.name,
                "path": entry.path,
                "size_bytes": stat.st_size,
                "extension": Path(entry.name).suffix.lower(),
                "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                "snippet": ""
            }
            
            # Extract text snippet for RAG context
            text_extensions = {'.txt', '.md', '.py', '.js', '.csv', '.json', '.html', '.css', '.ini', '.log'}
            if info["extension"] in text_extensions and stat.st_size > 0:
                try:
                    with open(entry.path, 'r', encoding='utf-8', errors='ignore') as f:
                        info["snippet"] = f.read(300).strip()
                except Exception:
                    pass

            files_info.append(info)
            
    return files_info
