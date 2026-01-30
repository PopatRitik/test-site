#!/usr/bin/env python3
"""
Entry point to run the worker process.

Usage:
    python run_worker.py [--max-jobs N]
"""
import argparse
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from service.worker import run_worker


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    
    parser = argparse.ArgumentParser(description="Run TaskMaster Worker")
    parser.add_argument(
        "--max-jobs",
        type=int,
        default=None,
        help="Maximum number of jobs to process (default: unlimited)",
    )
    args = parser.parse_args()
    
    run_worker(max_jobs=args.max_jobs)


if __name__ == "__main__":
    main()
