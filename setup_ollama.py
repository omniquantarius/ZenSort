import os
import sys
import shutil
import urllib.request
import subprocess
import time

def check_ollama():
    """Returns True if the ollama executable is found on the system."""
    return shutil.which('ollama') is not None

def install_ollama():
    """Downloads and runs the Ollama installer. Returns True if successfully completed/launched."""
    installer_url = "https://ollama.com/download/OllamaSetup.exe"
    installer_path = os.path.join(os.environ.get('TEMP', ''), 'OllamaSetup.exe')
    try:
        urllib.request.urlretrieve(installer_url, installer_path)
        subprocess.run([installer_path], check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(5)
        return True
    except Exception as e:
        print(f"Failed to install Ollama automatically: {e}")
        return False

def start_ollama():
    """Checks if Ollama service is running, starts it if not. Returns True if running."""
    try:
        res = subprocess.run(['ollama', 'list'], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if "could not connect" in res.stderr.lower() or "could not connect" in res.stdout.lower() or res.returncode != 0:
            if os.name == 'nt':
                subprocess.Popen(['ollama', 'serve'], creationflags=subprocess.CREATE_NO_WINDOW, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.Popen(['ollama', 'serve'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(3)
        return True
    except Exception as e:
        print(f"Warning: Could not verify if Ollama is running: {e}")
        return False

def check_and_install_ollama():
    if not check_ollama():
        print("Ollama not found. Beginning download and installation...")
        install_ollama()
    else:
        print("Ollama found.")
    
    start_ollama()
    return True

if __name__ == "__main__":
    check_and_install_ollama()
