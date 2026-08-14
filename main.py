"""
Project Xolan - Main Entry Point
Usage:
  python main.py        -> Starts FastAPI Unified REST & WebSocket Server (port 8000)
  python main.py --cli  -> Launches Interactive Voice/Text CLI Session
"""
import sys
import argparse

def main():
    parser = argparse.ArgumentParser(description="Project Xolan Master Agent System")
    parser.add_argument("--cli", action="store_true", help="Launch interactive CLI terminal session")
    parser.add_argument("--voice", action="store_true", help="Launch hands-free microphone voice mode")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host address for FastAPI server")
    parser.add_argument("--port", type=int, default=8888, help="Port for FastAPI server")
    args = parser.parse_args()

    if args.voice or args.cli:
        from xolan.cli import run_cli
        run_cli(hands_free=args.voice)
    else:
        import uvicorn
        print(f"Launching Project Xolan Master Server on http://{args.host}:{args.port}...")
        uvicorn.run("xolan.api.server:app", host=args.host, port=args.port, reload=False)

if __name__ == "__main__":
    main()
