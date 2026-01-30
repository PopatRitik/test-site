"""
Redis client for job queue and screenshot pub/sub.
"""
import json
import redis
import asyncio
from typing import Optional, AsyncGenerator, Callable
from datetime import datetime
import os

from .models import JobRequest, JobResponse, ScreenshotMessage


class RedisClient:
    """Manages Redis connections for job queue and pub/sub."""
    
    # Queue names
    JOB_QUEUE = "taskmaster:jobs:pending"
    JOB_RESULTS = "taskmaster:jobs:results"
    JOB_STATUS_PREFIX = "taskmaster:job:status:"
    
    # Pub/Sub channels
    SCREENSHOT_CHANNEL_PREFIX = "taskmaster:screenshots:"
    
    def __init__(
        self,
        host: str = None,
        port: int = None,
        db: int = 0,
        password: str = None,
    ):
        self.host = host or os.getenv("REDIS_HOST", "localhost")
        self.port = port or int(os.getenv("REDIS_PORT", "6379"))
        self.db = db
        self.password = password or os.getenv("REDIS_PASSWORD")
        
        self._sync_client: Optional[redis.Redis] = None
        self._async_client: Optional[redis.asyncio.Redis] = None
    
    @property
    def sync_client(self) -> redis.Redis:
        """Get synchronous Redis client (lazy initialization)."""
        if self._sync_client is None:
            self._sync_client = redis.Redis(
                host=self.host,
                port=self.port,
                db=self.db,
                password=self.password,
                decode_responses=True,
            )
        return self._sync_client
    
    @property
    def async_client(self) -> redis.asyncio.Redis:
        """Get async Redis client (lazy initialization)."""
        if self._async_client is None:
            self._async_client = redis.asyncio.Redis(
                host=self.host,
                port=self.port,
                db=self.db,
                password=self.password,
                decode_responses=True,
            )
        return self._async_client
    
    # =====================
    # Job Queue Operations
    # =====================
    
    def enqueue_job(self, job: JobRequest) -> str:
        """Add a job to the pending queue. Returns job_id."""
        job_data = job.model_dump_json()
        self.sync_client.rpush(self.JOB_QUEUE, job_data)
        # Store initial status
        self.set_job_status(job.job_id, JobResponse(
            job_id=job.job_id,
            status="pending",
        ))
        return job.job_id
    
    def dequeue_job(self, timeout: int = 0) -> Optional[JobRequest]:
        """Pop next job from queue. Blocks for timeout seconds (0 = forever)."""
        result = self.sync_client.blpop(self.JOB_QUEUE, timeout=timeout)
        if result:
            _, job_data = result
            return JobRequest.model_validate_json(job_data)
        return None
    
    def set_job_status(self, job_id: str, response: JobResponse) -> None:
        """Store job status/result."""
        key = f"{self.JOB_STATUS_PREFIX}{job_id}"
        self.sync_client.setex(
            key,
            3600 * 24,  # 24 hour TTL
            response.model_dump_json(),
        )
    
    def get_job_status(self, job_id: str) -> Optional[JobResponse]:
        """Get current job status."""
        key = f"{self.JOB_STATUS_PREFIX}{job_id}"
        data = self.sync_client.get(key)
        if data:
            return JobResponse.model_validate_json(data)
        return None
    
    async def get_job_status_async(self, job_id: str) -> Optional[JobResponse]:
        """Get current job status (async)."""
        key = f"{self.JOB_STATUS_PREFIX}{job_id}"
        data = await self.async_client.get(key)
        if data:
            return JobResponse.model_validate_json(data)
        return None
    
    # ==========================
    # Screenshot Pub/Sub
    # ==========================
    
    def publish_screenshot(self, job_id: str, message: ScreenshotMessage) -> int:
        """Publish a screenshot/status message for a job."""
        channel = f"{self.SCREENSHOT_CHANNEL_PREFIX}{job_id}"
        return self.sync_client.publish(channel, message.model_dump_json())
    
    async def subscribe_screenshots(
        self,
        job_id: str,
        on_message: Callable[[ScreenshotMessage], None] = None,
    ) -> AsyncGenerator[ScreenshotMessage, None]:
        """
        Subscribe to screenshot updates for a job.
        Yields ScreenshotMessage objects as they arrive.
        """
        channel = f"{self.SCREENSHOT_CHANNEL_PREFIX}{job_id}"
        pubsub = self.async_client.pubsub()
        await pubsub.subscribe(channel)
        
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    msg = ScreenshotMessage.model_validate_json(message["data"])
                    if on_message:
                        on_message(msg)
                    yield msg
                    # Stop if job completed or errored
                    if msg.type in ("complete", "error"):
                        break
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
    
    # ==========================
    # Cleanup
    # ==========================
    
    def close(self):
        """Close synchronous client."""
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None
    
    async def close_async(self):
        """Close async client."""
        if self._async_client:
            await self._async_client.close()
            self._async_client = None


# Singleton instance
_redis_client: Optional[RedisClient] = None


def get_redis_client() -> RedisClient:
    """Get or create the singleton Redis client."""
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client
