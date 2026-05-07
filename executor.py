import os
import json
import shutil
from pathlib import Path
from datetime import datetime

def safe_move(src, dst_dir, filename):
    """
    Moves file safely. Handles collisions with (1), (2), etc.
    Throws PermissionError if locked.
    """
    base, ext = os.path.splitext(filename)
    counter = 0
    
    new_filename = filename
    destination_file = dst_dir / new_filename
    
    while destination_file.exists():
        counter += 1
        new_filename = f"{base} ({counter}){ext}"
        destination_file = dst_dir / new_filename
        
    shutil.move(src, destination_file)
    return str(destination_file), new_filename


def execute_plan(target_dir, plan, log_dir):
    """
    Takes an approved plan and moves the files.
    Yields progress dicts for SSE/Streaming.
    Writes an audit log for reversibility. NEVER deletes files.
    """
    target_path = Path(target_dir).resolve()
    log_path = Path(log_dir).resolve() / "audit_log.json"
    
    if not log_path.parent.exists():
        log_path.parent.mkdir(parents=True, exist_ok=True)
    
    audit_entries = []
    
    if log_path.exists():
        try:
            with open(log_path, 'r', encoding='utf-8') as f:
                audit_entries = json.load(f)
        except Exception:
            pass

    total_files = len(plan)
    processed = 0

    for action in plan:
        original = Path(action["original_path"])
        folder = action["proposed_folder"]
        
        # Guard against weird LLM paths
        if any(c in folder for c in ['..', '/', '\\']):
            folder = folder.replace('..', '').replace('/', '_').replace('\\', '_')
            
        destination_dir = target_path / folder
        
        if not destination_dir.exists():
            destination_dir.mkdir(parents=True)
            
        try:
            new_path, final_filename = safe_move(original, destination_dir, action["filename"])
            audit_entries.append({
                "timestamp": datetime.now().isoformat(),
                "original_path": str(original),
                "new_path": str(new_path),
                "filename": final_filename
            })
            processed += 1
            yield {"status": "success", "file": action["filename"], "progress": f"{processed}/{total_files}"}
        except PermissionError:
            yield {"status": "error", "file": action["filename"], "error": "File locked by another program."}
        except Exception as e:
            yield {"status": "error", "file": action["filename"], "error": str(e)}
            
    # Write audit log
    with open(log_path, 'w', encoding='utf-8') as f:
        json.dump(audit_entries, f, indent=4)
        
    yield {"status": "complete", "log": str(log_path)}


def reverse_plan(log_dir):
    """
    Undo the previous execute_plan action by reversing moves in the audit log.
    """
    log_path = Path(log_dir).resolve() / "audit_log.json"
    if not log_path.exists():
        return False, "No audit log found."
        
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            audit_entries = json.load(f)
    except Exception:
        return False, "Failed to read audit log."
        
    if not audit_entries:
        return False, "Audit log is empty."

    succeeded = 0
    directories_to_clean = set()
    
    # Process in reverse order
    for entry in reversed(audit_entries):
        src = Path(entry["new_path"]) # The location it was moved to
        orig = Path(entry["original_path"]) # Where it came from
        directories_to_clean.add(src.parent)
        
        if src.exists():
            try:
                if not orig.parent.exists():
                    orig.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(src, orig)
                succeeded += 1
            except Exception as e:
                print(f"Failed to revert {src}: {e}")
                
    # Clean up empty folders that were created during execution
    # Sort descending by length so child directories are removed before parents
    for directory in sorted(directories_to_clean, key=lambda d: len(str(d)), reverse=True):
        if directory.exists() and directory.is_dir():
            try:
                os.rmdir(directory)
            except OSError:
                pass # Directory is not empty (contains other files), leave it alone

    # Move the log aside so we don't accidentally undo older stuff out of sync
    os.rename(log_path, log_path.with_name(f"audit_log_{int(datetime.now().timestamp())}.bak"))
    
    return True, f"Successfully restored {succeeded} files to their original locations and cleaned up empty folders."
