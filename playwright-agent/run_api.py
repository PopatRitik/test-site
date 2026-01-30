#!/usr/bin/env python3
"""
Entry point to run the FastAPI server.

Usage:
    python run_api.py [--host HOST] [--port PORT] [--reload]
"""
import argparse
import uvicorn


def main():
    parser = argparse.ArgumentParser(description="Run TaskMaster API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    args = parser.parse_args()
    
    uvicorn.run(
        "service.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
