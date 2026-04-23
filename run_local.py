"""Launch the Resume Screener as a local desktop app."""

import subprocess
import sys
import webbrowser
import threading
import time


def install_deps():
    """Install requirements if needed."""
    try:
        import flask
        import pdfplumber
        import docx
        import tabulate
    except ImportError:
        print("Installing dependencies...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            cwd=__import__("os").path.dirname(__import__("os").path.abspath(__file__)),
        )
        print("Dependencies installed.\n")


def open_browser():
    """Wait briefly for server to start, then open the browser."""
    time.sleep(1.5)
    webbrowser.open("http://localhost:5000")


if __name__ == "__main__":
    install_deps()

    print("Starting Resume Screener at http://localhost:5000")
    print("Press Ctrl+C to stop.\n")

    threading.Thread(target=open_browser, daemon=True).start()

    from app import app
    app.run(host="127.0.0.1", port=5000, debug=False)
