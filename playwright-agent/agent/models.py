"""Data models for the Playwright Healing Agent."""

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional
from pydantic import BaseModel, Field


class ExecutionStatus(str, Enum):
    """Status of script execution."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


class ErrorType(str, Enum):
    """Type of error encountered."""
    SELECTOR_NOT_FOUND = "selector_not_found"
    TIMEOUT = "timeout"
    NAVIGATION_ERROR = "navigation_error"
    SCRIPT_ERROR = "script_error"
    VALIDATION_ERROR = "validation_error"
    UNKNOWN = "unknown"


class DOMElement(BaseModel):
    """Represents an interactive DOM element."""
    tag_name: str
    element_id: Optional[str] = None
    name: Optional[str] = None
    classes: list[str] = Field(default_factory=list)
    text_content: Optional[str] = None
    aria_label: Optional[str] = None
    aria_role: Optional[str] = None
    placeholder: Optional[str] = None
    href: Optional[str] = None
    input_type: Optional[str] = None
    data_attributes: dict[str, str] = Field(default_factory=dict)
    suggested_selector: str = ""
    
    def to_summary(self) -> str:
        """Return a concise string representation for LLM."""
        parts = [f"<{self.tag_name}"]
        if self.element_id:
            parts.append(f' id="{self.element_id}"')
        if self.aria_label:
            parts.append(f' aria-label="{self.aria_label}"')
        if self.aria_role:
            parts.append(f' role="{self.aria_role}"')
        if self.text_content:
            text = self.text_content[:50] + "..." if len(self.text_content) > 50 else self.text_content
            parts.append(f'>{text}</{self.tag_name}>')
        else:
            parts.append("/>")
        return "".join(parts)


class ErrorContext(BaseModel):
    """Context captured when an error occurs."""
    error_type: ErrorType
    exception_type: str
    exception_message: str
    traceback: Optional[str] = None
    failed_line: Optional[str] = None
    failed_selector: Optional[str] = None
    page_url: Optional[str] = None
    page_title: Optional[str] = None
    dom_snapshot_path: Optional[Path] = None
    screenshot_path: Optional[Path] = None
    console_logs: list[str] = Field(default_factory=list)
    network_errors: list[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)

    def to_llm_context(self) -> str:
        """Format error context for LLM consumption."""
        parts = [
            f"Error Type: {self.error_type.value}",
            f"Exception: {self.exception_type}: {self.exception_message}",
        ]
        if self.failed_selector:
            parts.append(f"Failed Selector: {self.failed_selector}")
        if self.failed_line:
            parts.append(f"Failed Line: {self.failed_line}")
        if self.page_url:
            parts.append(f"Page URL: {self.page_url}")
        if self.console_logs:
            parts.append(f"Console Logs: {self.console_logs[-5:]}")  # Last 5
        return "\n".join(parts)


class ExecutionResult(BaseModel):
    """Result of a script execution attempt."""
    status: ExecutionStatus
    return_value: Optional[Any] = None
    error: Optional[ErrorContext] = None
    duration_ms: int = 0
    screenshot_before: Optional[Path] = None
    screenshot_after: Optional[Path] = None
    dom_snapshot: Optional[str] = None
    visible_text: Optional[str] = None
    iteration: int = 1


class GoalValidation(BaseModel):
    """Result of goal validation by LLM."""
    achieved: bool
    confidence: int = Field(ge=0, le=100)
    reasoning: str
    missing_steps: list[str] = Field(default_factory=list)


class ScriptModification(BaseModel):
    """A modification to be applied to the script."""
    original_code: str
    modified_code: str
    explanation: str
    affected_lines: list[int] = Field(default_factory=list)


class AgentState(BaseModel):
    """State maintained by the LangGraph agent."""
    # Input
    script_path: Path
    script_content: str
    url: str
    goal: str
    
    # Current state
    current_script: str
    iteration: int = 0
    max_iterations: int = 10
    
    # Browser state
    browser_connected: bool = False
    current_page_url: Optional[str] = None
    current_page_title: Optional[str] = None
    
    # Execution history
    execution_results: list[ExecutionResult] = Field(default_factory=list)
    error_history: list[ErrorContext] = Field(default_factory=list)
    modifications: list[ScriptModification] = Field(default_factory=list)
    
    # Final result
    goal_achieved: bool = False
    final_result: Optional[Any] = None
    final_validation: Optional[GoalValidation] = None
    
    # Report directory
    report_dir: Optional[Path] = None
    
    # Messages for LangGraph (agent conversation)
    messages: list[Any] = Field(default_factory=list)
    
    class Config:
        arbitrary_types_allowed = True


class ElementSearchResult(BaseModel):
    """Result of searching for elements in the DOM."""
    query: str
    found_count: int
    elements: list[DOMElement] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class SelectorTestResult(BaseModel):
    """Result of testing a selector."""
    selector: str
    found: bool
    element_count: int = 0
    element_info: Optional[DOMElement] = None
    is_visible: bool = False
    is_enabled: bool = False
    error: Optional[str] = None


class FullReport(BaseModel):
    """Complete execution report."""
    task_id: str
    script_path: str
    url: str
    goal: str
    
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: int = 0
    
    total_iterations: int = 0
    goal_achieved: bool = False
    final_result: Optional[Any] = None
    
    original_script: str
    final_script: str
    
    execution_history: list[ExecutionResult] = Field(default_factory=list)
    modifications: list[dict] = Field(default_factory=list)  # Track script modifications
    
    screenshots: list[str] = Field(default_factory=list)
    dom_snapshots: list[str] = Field(default_factory=list)
