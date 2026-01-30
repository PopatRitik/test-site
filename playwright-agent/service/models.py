"""
Service layer Pydantic models for job queue and WebSocket communication.
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
import uuid


class JobRequest(BaseModel):
    """Request to execute a Playwright script with self-healing."""
    job_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    script: str = Field(..., description="Python Playwright script to execute")
    goal: str = Field(..., description="Natural language description of expected outcome")
    max_iterations: int = Field(default=5, ge=1, le=20, description="Maximum healing attempts")
    screenshot_interval: float = Field(default=1.0, ge=0.1, le=10.0, description="Seconds between screenshot broadcasts")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class JobResponse(BaseModel):
    """Response after job completion."""
    job_id: str
    status: Literal["pending", "running", "success", "failed", "cancelled"]
    success: bool = False
    goal_achieved: bool = False
    iterations: int = 0
    original_script: Optional[str] = None
    final_script: Optional[str] = None
    error: Optional[str] = None
    report_path: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None


class ScreenshotMessage(BaseModel):
    """WebSocket message containing a screenshot update."""
    job_id: str
    type: Literal["screenshot", "status", "log", "complete", "error"]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    # For screenshot type
    screenshot_base64: Optional[str] = None
    # For status type
    status: Optional[str] = None
    iteration: Optional[int] = None
    # For log type
    message: Optional[str] = None
    level: Literal["debug", "info", "warning", "error"] = "info"
    # For complete type
    result: Optional[JobResponse] = None
    # For error type
    error: Optional[str] = None


class JobStatusRequest(BaseModel):
    """Request to check job status."""
    job_id: str


class CancelJobRequest(BaseModel):
    """Request to cancel a running job."""
    job_id: str
