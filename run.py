import os, socket, threading, webbrowser
from app import create_app

app = create_app()


def free_port(start=5000):
    """Return the first port that nothing is listening on (so an old project can't block us)."""
    for p in range(start, start + 30):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    return start


if __name__ == "__main__":
    port = int(os.environ.get("PORT", free_port()))
    url = f"http://127.0.0.1:{port}"
    print("\n  AUREVIA is running from:", os.path.dirname(os.path.abspath(__file__)))
    print("  Open this address:", url, "\n  Stop with CTRL + C\n")
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(port=port, debug=True, use_reloader=False)
