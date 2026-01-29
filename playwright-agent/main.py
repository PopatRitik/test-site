#!/usr/bin/env python
"""CLI entry point for the Self-Healing Playwright Agent."""

import argparse
import asyncio
import sys
from pathlib import Path

from rich.console import Console

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import config
from agent.orchestrator import PlaywrightHealingAgent

console = Console()


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Self-Healing Playwright Agent - Execute and auto-fix Playwright scripts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --script scripts/search.py --url "https://example.com" --goal "Search for laptops"
  python main.py -s scripts/login.py -u "https://app.example.com" -g "Login and navigate to dashboard"
  
Environment Variables (or use .env file):
  AZURE_OPENAI_ENDPOINT     Azure OpenAI endpoint URL
  AZURE_OPENAI_API_KEY      Azure OpenAI API key
  AZURE_OPENAI_DEPLOYMENT   Model deployment name (default: gpt-4o)
""",
    )
    
    parser.add_argument(
        "-s", "--script",
        type=Path,
        required=True,
        help="Path to the Playwright Python script file",
    )
    
    parser.add_argument(
        "-u", "--url",
        type=str,
        required=True,
        help="Target URL to navigate to",
    )
    
    parser.add_argument(
        "-g", "--goal",
        type=str,
        required=True,
        help="Natural language description of what the script should achieve",
    )
    
    parser.add_argument(
        "-m", "--max-iterations",
        type=int,
        default=10,
        help="Maximum number of healing iterations (default: 10)",
    )
    
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode (default: headed)",
    )
    
    parser.add_argument(
        "--slow-mo",
        type=int,
        default=500,
        help="Slow down actions by this many milliseconds (default: 500)",
    )
    
    return parser.parse_args()


async def main() -> int:
    """Main entry point."""
    args = parse_args()
    
    # Validate script exists
    if not args.script.exists():
        console.print(f"[red]Error: Script file not found: {args.script}[/red]")
        return 1
    
    # Validate config
    try:
        config.validate()
    except ValueError as e:
        console.print(f"[red]Configuration error: {e}[/red]")
        console.print("[yellow]Set environment variables or create a .env file[/yellow]")
        return 1
    
    # Override config from CLI
    if args.headless:
        config.HEADLESS = True
    if args.slow_mo:
        config.SLOW_MO_MS = args.slow_mo
    
    # Run agent
    agent = PlaywrightHealingAgent()
    
    try:
        report = await agent.run(
            script_path=args.script,
            url=args.url,
            goal=args.goal,
            max_iterations=args.max_iterations,
        )
        
        return 0 if report.goal_achieved else 1
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        return 130
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
