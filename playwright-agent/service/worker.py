"""
Worker process that consumes jobs from Redis queue and executes the agent.
Broadcasts screenshots via Redis pub/sub for WebSocket clients.
"""
import asyncio
import base64
import threading
import time
import signal
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
import logging

from rich.console import Console
from rich.panel import Panel

from .models import JobRequest, JobResponse, ScreenshotMessage
from .redis_client import get_redis_client, RedisClient
from agent.browser import BrowserManager
from agent.orchestrator import create_agent, run_agent
from config import config

logger = logging.getLogger(__name__)
console = Console()


class BrowserManagerWithStreaming(BrowserManager):
    """
    Extended BrowserManager that captures screenshots at intervals
    and publishes them to Redis for WebSocket streaming.
    """
    
    def __init__(self, job_id: str, redis: RedisClient, screenshot_interval: float = 1.0):
        super().__init__(
            headless=True,  # Headless for server - screenshots are streamed
            slow_mo=50,  # Faster for server mode
        )
        self.job_id = job_id
        self.redis = redis
        self.screenshot_interval = screenshot_interval
        self._screenshot_thread: Optional[threading.Thread] = None
        self._stop_streaming = threading.Event()
    
    def start_streaming(self):
        """Start background thread that captures and publishes screenshots."""
        if self._screenshot_thread is not None:
            return
        
        self._stop_streaming.clear()
        self._screenshot_thread = threading.Thread(
            target=self._streaming_loop,
            daemon=True,
        )
        self._screenshot_thread.start()
        logger.info(f"[{self.job_id}] Screenshot streaming started")
    
    def stop_streaming(self):
        """Stop the screenshot streaming thread."""
        if self._screenshot_thread is None:
            return
        
        self._stop_streaming.set()
        self._screenshot_thread.join(timeout=5.0)
        self._screenshot_thread = None
        logger.info(f"[{self.job_id}] Screenshot streaming stopped")
    
    def _streaming_loop(self):
        """Background loop that captures and publishes screenshots."""
        while not self._stop_streaming.is_set():
            try:
                if self.page is not None:
                    # Capture screenshot as bytes
                    screenshot_bytes = self.page.screenshot(type="png")
                    screenshot_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
                    
                    # Publish to Redis
                    message = ScreenshotMessage(
                        job_id=self.job_id,
                        type="screenshot",
                        screenshot_base64=screenshot_b64,
                    )
                    self.redis.publish_screenshot(self.job_id, message)
            except Exception as e:
                # Page might be navigating or closed
                logger.debug(f"Screenshot capture error: {e}")
            
            # Wait for interval
            self._stop_streaming.wait(self.screenshot_interval)
    
    def publish_log(self, message: str, level: str = "info"):
        """Publish a log message to WebSocket clients."""
        msg = ScreenshotMessage(
            job_id=self.job_id,
            type="log",
            message=message,
            level=level,
        )
        self.redis.publish_screenshot(self.job_id, msg)
    
    def publish_status(self, status: str, iteration: int = None):
        """Publish a status update to WebSocket clients."""
        msg = ScreenshotMessage(
            job_id=self.job_id,
            type="status",
            status=status,
            iteration=iteration,
        )
        self.redis.publish_screenshot(self.job_id, msg)


def process_job(job: JobRequest, redis: RedisClient) -> JobResponse:
    """
    Process a single job: run the agent with screenshot streaming.
    """
    job_id = job.job_id
    started_at = datetime.utcnow()
    
    console.print(Panel(
        f"[bold cyan]Processing Job: {job_id}[/bold cyan]\n"
        f"Goal: {job.goal}\n"
        f"Max iterations: {job.max_iterations}",
        title="Worker",
    ))
    
    # Update status to running
    response = JobResponse(
        job_id=job_id,
        status="running",
        original_script=job.script,
        started_at=started_at,
    )
    redis.set_job_status(job_id, response)
    
    # Create browser manager with streaming
    browser = BrowserManagerWithStreaming(
        job_id=job_id,
        redis=redis,
        screenshot_interval=job.screenshot_interval,
    )
    
    try:
        browser.start()
        browser.start_streaming()
        browser.publish_status("running", iteration=0)
        browser.publish_log(f"Starting agent for goal: {job.goal}")
        
        # Create and run the agent
        agent = create_agent(browser)
        
        # Run the agent workflow
        final_state = run_agent(
            agent=agent,
            script=job.script,
            goal=job.goal,
            max_iterations=job.max_iterations,
        )
        
        # Determine success
        success = final_state.get("goal_achieved", False)
        iterations = final_state.get("iteration", 0)
        final_script = final_state.get("current_script", job.script)
        
        # Save report
        report_path = None
        report = final_state.get("report")
        if report:
            reports_dir = Path("reports")
            reports_dir.mkdir(exist_ok=True)
            report_path = str(reports_dir / f"{job_id}_report.json")
            with open(report_path, "w") as f:
                f.write(report.model_dump_json(indent=2))
        
        completed_at = datetime.utcnow()
        duration = (completed_at - started_at).total_seconds()
        
        response = JobResponse(
            job_id=job_id,
            status="success" if success else "failed",
            success=success,
            goal_achieved=success,
            iterations=iterations,
            original_script=job.script,
            final_script=final_script,
            report_path=report_path,
            started_at=started_at,
            completed_at=completed_at,
            duration_seconds=duration,
        )
        
        browser.publish_log(
            f"Job completed: {'SUCCESS' if success else 'FAILED'} after {iterations} iterations",
            level="info" if success else "warning",
        )
        
    except Exception as e:
        logger.exception(f"Job {job_id} failed with error")
        completed_at = datetime.utcnow()
        duration = (completed_at - started_at).total_seconds()
        
        response = JobResponse(
            job_id=job_id,
            status="failed",
            success=False,
            error=str(e),
            original_script=job.script,
            started_at=started_at,
            completed_at=completed_at,
            duration_seconds=duration,
        )
        
        browser.publish_log(f"Job failed with error: {e}", level="error")
        
    finally:
        browser.stop_streaming()
        browser.close()
    
    # Store final status
    redis.set_job_status(job_id, response)
    
    # Publish completion message
    complete_msg = ScreenshotMessage(
        job_id=job_id,
        type="complete",
        result=response,
    )
    redis.publish_screenshot(job_id, complete_msg)
    
    return response


def run_worker(max_jobs: int = None):
    """
    Main worker loop. Processes jobs from Redis queue.
    
    Args:
        max_jobs: Maximum number of jobs to process (None = infinite)
    """
    redis = get_redis_client()
    jobs_processed = 0
    shutdown_requested = False
    
    def handle_shutdown(signum, frame):
        nonlocal shutdown_requested
        console.print("\n[yellow]Shutdown requested, finishing current job...[/yellow]")
        shutdown_requested = True
    
    # Handle graceful shutdown
    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)
    
    console.print(Panel(
        "[bold green]TaskMaster Worker Started[/bold green]\n"
        f"Redis: {redis.host}:{redis.port}\n"
        f"Queue: {redis.JOB_QUEUE}\n"
        f"Max jobs: {max_jobs or 'unlimited'}",
        title="Worker",
    ))
    
    try:
        while not shutdown_requested:
            if max_jobs and jobs_processed >= max_jobs:
                console.print(f"[green]Processed {max_jobs} jobs, exiting.[/green]")
                break
            
            console.print("[dim]Waiting for next job...[/dim]")
            
            # Block waiting for job (with timeout so we can check shutdown flag)
            job = redis.dequeue_job(timeout=5)
            
            if job is None:
                continue  # Timeout, check shutdown flag and retry
            
            # Check if job was cancelled while in queue
            status = redis.get_job_status(job.job_id)
            if status and status.status == "cancelled":
                console.print(f"[yellow]Job {job.job_id} was cancelled, skipping.[/yellow]")
                continue
            
            # Process the job
            try:
                result = process_job(job, redis)
                jobs_processed += 1
                
                status_color = "green" if result.success else "red"
                console.print(f"[{status_color}]Job {job.job_id} completed: {result.status}[/{status_color}]")
                
            except Exception as e:
                logger.exception(f"Unexpected error processing job {job.job_id}")
                console.print(f"[red]Job {job.job_id} failed: {e}[/red]")
                
    finally:
        redis.close()
        console.print("[bold]Worker stopped.[/bold]")


if __name__ == "__main__":
    import argparse
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    
    parser = argparse.ArgumentParser(description="TaskMaster Worker")
    parser.add_argument("--max-jobs", type=int, help="Maximum jobs to process")
    args = parser.parse_args()
    
    run_worker(max_jobs=args.max_jobs)
