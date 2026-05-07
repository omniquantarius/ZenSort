from flask import Flask, request, jsonify, render_template, Response
import os
import json
from scanner import scan_directory
from llm_engine import generate_proposal, validate_proposal
from executor import execute_plan, reverse_plan
from setup_ollama import check_ollama, install_ollama, start_ollama
import webbrowser
from threading import Timer, Thread
import sys
import signal

if getattr(sys, 'frozen', False):
    template_folder = os.path.join(sys._MEIPASS, 'templates')
    static_folder = os.path.join(sys._MEIPASS, 'static')
    app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)
else:
    app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/setup', methods=['POST'])
def setup():
    # Deprecated for UI separation, using check_ollama instead
    pass

@app.route('/api/check_ollama', methods=['GET'])
def check_ollama_route():
    is_installed = check_ollama()
    is_running = False
    if is_installed:
        is_running = start_ollama()
    return jsonify({"installed": is_installed, "running": is_running})

@app.route('/api/install_ollama', methods=['POST'])
def install_ollama_route():
    success = install_ollama()
    if success:
        start_ollama()
    return jsonify({"success": success})

@app.route('/api/models', methods=['GET'])
def get_models():
    import requests
    try:
        response = requests.get('http://localhost:11434/api/tags', timeout=5)
        response.raise_for_status()
        data = response.json()
        models = [m['name'] for m in data.get('models', [])]
        return jsonify({"models": models})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/browse', methods=['GET'])
def browse_folder():
    import tkinter as tk
    from tkinter import filedialog
    
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    folder_path = filedialog.askdirectory()
    root.destroy()
    
    return jsonify({"path": folder_path})

@app.route('/api/scan', methods=['POST'])
def scan():
    data = request.json
    target_dir = data.get('target', '')
    
    if not os.path.exists(target_dir):
        return jsonify({"error": "Directory does not exist."}), 400
        
    try:
        files_info = scan_directory(target_dir)
        return jsonify({"files": files_info, "count": len(files_info)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/propose', methods=['POST'])
def propose():
    data = request.json
    files_info = data.get('files', [])
    model = data.get('model', 'phi3')
    
    if not files_info:
        return jsonify({"error": "No files provided."}), 400
        
    def generate():
        try:
            for progress_update in generate_proposal(files_info, model=model):
                yield json.dumps(progress_update) + "\n"
        except Exception as e:
            yield json.dumps({"status": "error", "error": str(e)}) + "\n"

    # We return NDJSON (Newline Delimited JSON) via stream
    return Response(generate(), mimetype='application/x-ndjson')

@app.route('/api/execute', methods=['POST'])
def execute():
    data = request.json
    plan = data.get('plan', [])
    target_dir = data.get('target', '')
    
    if not plan or not target_dir:
        return jsonify({"error": "Missing plan or target directory."}), 400
        
    if getattr(sys, 'frozen', False):
        log_dir = os.path.dirname(sys.executable)
    else:
        log_dir = os.path.dirname(os.path.abspath(__file__))
    
    def generate():
        try:
            for progress_update in execute_plan(target_dir, plan, log_dir=log_dir):
                yield json.dumps(progress_update) + "\n"
        except Exception as e:
            yield json.dumps({"status": "error", "error": str(e)}) + "\n"

    # We return NDJSON (Newline Delimited JSON) via stream
    return Response(generate(), mimetype='application/x-ndjson')

@app.route('/api/undo', methods=['POST'])
def undo():
    if getattr(sys, 'frozen', False):
        log_dir = os.path.dirname(sys.executable)
    else:
        log_dir = os.path.dirname(os.path.abspath(__file__))
    try:
        success, message = reverse_plan(log_dir)
        if success:
            return jsonify({"success": True, "message": message})
        else:
            return jsonify({"success": False, "error": message}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/shutdown', methods=['POST'])
def shutdown():
    """Gracefully shut down the entire application."""
    def _shutdown():
        import time
        time.sleep(0.5)
        os._exit(0)
    Thread(target=_shutdown, daemon=True).start()
    return jsonify({"success": True, "message": "Server shutting down..."})

def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000")

def create_tray_icon():
    """Creates a system tray icon with Open/Quit options."""
    try:
        import pystray
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("pystray/Pillow not available, skipping tray icon.")
        return None
    
    # Draw a simple icon: a dark rounded square with "LS" text
    size = 64
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Background circle
    draw.ellipse([4, 4, size-4, size-4], fill=(99, 102, 241))
    # "LS" text centered
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except Exception:
        font = ImageFont.load_default()
    draw.text((size//2, size//2), "LS", fill="white", font=font, anchor="mm")
    
    def on_open(icon, item):
        webbrowser.open_new("http://127.0.0.1:5000")
    
    def on_quit(icon, item):
        icon.stop()
        os._exit(0)
    
    menu = pystray.Menu(
        pystray.MenuItem("Open ZenSort", on_open, default=True),
        pystray.MenuItem("Quit ZenSort", on_quit)
    )
    
    icon = pystray.Icon("ZenSort", img, "ZenSort - Running", menu)
    return icon

if __name__ == '__main__':
    # Start Ollama service automatically if it's installed
    if check_ollama():
        start_ollama()
        
    is_frozen = getattr(sys, 'frozen', False)
    
    # Only open browser once (avoid double tabs from Werkzeug reloader)
    if not is_frozen and os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        Timer(1.5, open_browser).start()
    elif is_frozen:
        Timer(1.5, open_browser).start()
    
    # Run Flask in a daemon thread so the main thread can host the tray icon
    # Note: debug/reloader must be off in a thread (signals require main thread)
    def run_flask():
        app.run(debug=False, port=5000, use_reloader=False)
    
    flask_thread = Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    # System tray icon runs on the main thread (required on Windows)
    tray_icon = create_tray_icon()
    if tray_icon:
        tray_icon.run()  # Blocks main thread until user clicks Quit
    else:
        # Fallback: just keep the main thread alive
        try:
            flask_thread.join()
        except KeyboardInterrupt:
            sys.exit(0)
