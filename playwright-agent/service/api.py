"""
FastAPI REST API and WebSocket server for the self-healing agent.
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
from typing import Dict, Set
import logging

from .models import JobRequest, JobResponse, ScreenshotMessage
from .redis_client import get_redis_client, RedisClient

logger = logging.getLogger(__name__)


# Track active WebSocket connections per job
active_connections: Dict[str, Set[WebSocket]] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("Starting TaskMaster API server...")
    yield
    # Cleanup
    redis = get_redis_client()
    await redis.close_async()
    logger.info("TaskMaster API server stopped.")


app = FastAPI(
    title="TaskMaster Self-Healing Agent API",
    description="Submit Playwright scripts for execution with automatic self-healing",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ====================
# REST Endpoints
# ====================

@app.post("/jobs", response_model=JobResponse)
async def submit_job(request: JobRequest) -> JobResponse:
    """
    Submit a new job to the queue.
    Returns immediately with job_id for tracking.
    """
    redis = get_redis_client()
    job_id = redis.enqueue_job(request)
    
    logger.info(f"Job {job_id} submitted to queue")
    
    return JobResponse(
        job_id=job_id,
        status="pending",
    )


@app.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job_status(job_id: str) -> JobResponse:
    """Get the current status of a job."""
    redis = get_redis_client()
    status = await redis.get_job_status_async(job_id)
    
    if not status:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    return status


@app.delete("/jobs/{job_id}")
async def cancel_job(job_id: str) -> dict:
    """
    Request cancellation of a running job.
    Note: Cancellation is best-effort; the worker checks for cancel requests.
    """
    redis = get_redis_client()
    status = await redis.get_job_status_async(job_id)
    
    if not status:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    if status.status in ("success", "failed", "cancelled"):
        return {"message": f"Job already {status.status}"}
    
    # Mark as cancelled
    status.status = "cancelled"
    redis.set_job_status(job_id, status)
    
    return {"message": f"Job {job_id} cancellation requested"}


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    redis = get_redis_client()
    try:
        await redis.async_client.ping()
        redis_status = "connected"
    except Exception as e:
        redis_status = f"error: {e}"
    
    return {
        "status": "healthy",
        "redis": redis_status,
    }


# ====================
# WebSocket Endpoint
# ====================

@app.websocket("/ws/jobs/{job_id}")
async def websocket_job_stream(websocket: WebSocket, job_id: str):
    """
    WebSocket endpoint for streaming job progress and screenshots.
    
    Connect to this endpoint after submitting a job to receive:
    - screenshot: Base64-encoded screenshot updates
    - status: Job status changes (running, iteration N, etc.)
    - log: Agent log messages
    - complete: Final result when job finishes
    - error: Error details if job fails
    """
    await websocket.accept()
    
    # Track this connection
    if job_id not in active_connections:
        active_connections[job_id] = set()
    active_connections[job_id].add(websocket)
    
    redis = get_redis_client()
    
    try:
        # First, send current status
        status = await redis.get_job_status_async(job_id)
        if status:
            await websocket.send_json({
                "type": "status",
                "job_id": job_id,
                "status": status.status,
            })
            
            # If job already complete, send result and close
            if status.status in ("success", "failed", "cancelled"):
                await websocket.send_json(
                    ScreenshotMessage(
                        job_id=job_id,
                        type="complete",
                        result=status,
                    ).model_dump(mode="json")
                )
                return
        
        # Subscribe to Redis pub/sub for this job
        async for message in redis.subscribe_screenshots(job_id):
            try:
                await websocket.send_json(message.model_dump(mode="json"))
            except Exception as e:
                logger.warning(f"Failed to send to websocket: {e}")
                break
            
            if message.type in ("complete", "error"):
                break
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for job {job_id}")
    except Exception as e:
        logger.error(f"WebSocket error for job {job_id}: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "job_id": job_id,
                "error": str(e),
            })
        except:
            pass
    finally:
        # Cleanup connection tracking
        if job_id in active_connections:
            active_connections[job_id].discard(websocket)
            if not active_connections[job_id]:
                del active_connections[job_id]


# ====================
# Helper to broadcast to all WebSocket clients
# ====================

async def broadcast_to_job(job_id: str, message: ScreenshotMessage):
    """Broadcast a message to all WebSocket clients watching a job."""
    if job_id not in active_connections:
        return
    
    disconnected = set()
    for ws in active_connections[job_id]:
        try:
            await ws.send_json(message.model_dump(mode="json"))
        except Exception:
            disconnected.add(ws)
    
    # Cleanup disconnected
    for ws in disconnected:
        active_connections[job_id].discard(ws)
