# ZenSort

ZenSort is a local-first, privacy-focused intelligent file organizer powered by the CIA triad (Confidentiality, Integrity, Availability). It automatically scans a given directory, leverages a hybrid AI architecture (combining generative models like Phi3 and embedding models like embeddinggemma) to categorize files logically, and non-destructively moves them into tidy folders—all without sending a single byte of your personal data to the cloud.

## Features

- **100% Local Inference**: Your files never leave your computer. We integrate directly with local Ollama instances to synthesize organizational metadata using a two-step generative and embedding process.
- **Automated Setup Check**: Upon launch, the web interface will confirm if Ollama is accessible. If not, it can silently bootstrap the service.
- **Sleek Web Interface**: Designed for all user levels, utilizing a visually rich glassmorphic interface to guide you through selecting a folder and applying changes.
- **Non-Destructive**: Files are safely relocated, never deleted. An `audit_log.json` file is produced so you always know exactly where a file went and when.

## Installation

Ensure you have Python installed, then set up the dependencies:

```bash
pip install -r requirements.txt
```

*Note: You do not need to manually install Ollama before running the app. The system will detect if it is missing and pull down the Windows installer for you.*

## Usage

Start the web application by running:

```bash
python web_app.py
```

This will automatically open your default browser to `http://127.0.0.1:5000`. 
1. Enter the absolute path to the directory you wish to organize.
2. Click **Scan**.
3. Select your generative model (use `phi3` or similar for taxonomy generation, or `mock` for rapid testing).
4. Click **Generate AI Proposal**.
5. Once you're satisfied with the proposed destinations, click **Apply Changes**.

## Architecture & Code Structure

The repository is modularized into distinct components to ensure it remains scalable and enterprise-ready. This project utilizes a **Hybrid AI Architecture**: first, a generative LLM brainstorms the optimal folder taxonomy for your specific files. Then, a dedicated embedding model (like `embeddinggemma:300m`) generates neural vectors for both the folders and the files, mapping each file to its closest semantic category via cosine similarity.

- `web_app.py`: The main entrypoint. A lightweight Flask application that exposes local REST endpoints and serves the user interface.
- `setup_ollama.py`: Utility module invoked by the frontend to verify `ollama`. Downloads `OllamaSetup.exe` if completely absent, and forcibly boots the `ollama serve` process if the daemon isn't running.
- `scanner.py`: Extracts minimal, uninvasive metadata (filename, extension, size, creation date) without following risky symlinks.
- `llm_engine.py`: Orchestrates the two-step hybrid approach. Sends sample filenames to the generative LLM to build a contextual taxonomy list, and utilizes the embedding model to dynamically sort every file.
- `vector_engine.py`: Handles communication with Ollama's embedding API and performs mathematical operations (like calculating cosine similarity) between text vectors.
- `executor.py`: Translates the AI's approved dictionary map into physical file moves (`shutil.move`), emitting the append-only local audit logs and allowing for a full "Undo" operation.

### Frontend Components (`/templates/` & `/static/`)
- `index.html`: Holds the scaffolding of the single-page application.
- `style.css`: Provides the dark mode aesthetic, layout responsiveness, and modern micro-animations.
- `app.js`: Connects the DOM to the underlying `web_app.py` APIs using Javascript `fetch()`.

## License
MIT License. Feel free to fork and adapt into your own system programming pipelines!
