"""Friendly launcher for the Student Grade Management System."""

import argparse
import threading
import webbrowser

from app import app


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Student Grade Management System server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5000, help="Port number (default: 5000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the browser")
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}"
    print("=" * 64)
    print("  GradePulse — Student Grade Management System")
    print(f"  Server URL : {url}")
    print(f"  Demo Login : {app.config['DEFAULT_ADMIN_USERNAME']} / {app.config['DEFAULT_ADMIN_PASSWORD']}")
    print("  Press CTRL+C to stop the server.")
    print("=" * 64)

    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
