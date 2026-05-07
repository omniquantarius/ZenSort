import os
import sys
import argparse
from scanner import scan_directory
from llm_engine import generate_proposal
from executor import execute_plan

def print_banner():
    print("========================================")
    print("      ZenSort - Directory Agent     ")
    print("========================================")
    print("Analyzing your files using local-first AI.")
    print("We strictly follow the CIA Triad.")
    print("----------------------------------------\n")

def main():
    parser = argparse.ArgumentParser(description="Local-first AI Directory Organizer")
    parser.add_argument("target", help="The directory you want to organize")
    parser.add_argument("--model", default="phi3", help="The Ollama model to use")
    
    args = parser.parse_args()
    
    print_banner()
    
    target_dir = args.target
    if not os.path.exists(target_dir):
        print(f"Error: Directory {target_dir} does not exist.")
        sys.exit(1)
        
    print(f"Scanning {target_dir}...")
    files_info = scan_directory(target_dir)
    
    if not files_info:
        print("No files discovered in the target directory (excluding subdirectories).")
        sys.exit(0)
        
    print(f"Found {len(files_info)} files. Generating proposal with {args.model}...")
    plan = generate_proposal(files_info, model=args.model)
    
    if not plan:
        print("Failed to generate a valid proposal.")
        sys.exit(1)
        
    # Phase 3: User Review
    print("\n--- Proposed Organization Map ---")
    for action in plan:
        print(f"{action['filename']}  --->  [{action['proposed_folder']}]")
    print("---------------------------------")
    
    res = input("\nDo you want to apply these non-destructive changes? (y/N): ")
    if res.lower().strip() == 'y':
        # Local log in the same dir or inside the app dir
        log_dir = os.path.dirname(os.path.abspath(__file__))
        execute_plan(target_dir, plan, log_dir=log_dir)
    else:
        print("Operation cancelled. No files were modified.")

if __name__ == "__main__":
    main()
