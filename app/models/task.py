from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from enum import Enum
from datetime import datetime

class TaskType(str, Enum):
    """Task types enumeration"""
    POST = "post"
    COMMENT = "comment"
    LIKE = "like"
    FOLLOW = "follow"
    ENGAGE = "engage"

class TaskStatus(str, Enum):
    """Task status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class Task(BaseModel):
    """Individual task model"""
    id: str = Field(..., description="Unique task identifier")
    type: TaskType = Field(..., description="Type of task")
    description: str = Field(..., description="Human-readable task description")
    content: Optional[str] = Field(None, description="Content for posts/comments")
    platform: str = Field(..., description="Target platform")
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="Current task status")
    created_at: datetime = Field(default_factory=datetime.now, description="Task creation timestamp")
    started_at: Optional[datetime] = Field(None, description="Task start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Task completion timestamp")
    error_message: Optional[str] = Field(None, description="Error message if task failed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional task metadata")

class TaskList(BaseModel):
    """Task list model for user confirmation"""
    id: str = Field(..., description="Unique task list identifier")
    tasks: List[Task] = Field(..., description="List of tasks")
    estimated_duration: int = Field(..., description="Estimated duration in minutes")
    platforms: List[str] = Field(..., description="Target platforms")
    created_at: datetime = Field(default_factory=datetime.now, description="Task list creation timestamp")
    confirmed: bool = Field(default=False, description="Whether user has confirmed the task list")

class TaskExecutionRequest(BaseModel):
    """Request model for task execution and planning"""
    prompt: str = Field(..., description="User's natural language prompt")
    platforms: List[str] = Field(default=[], description="Target platforms")
    # Accept rule objects from the UI; backend may map/ignore as needed
    rules: List[Dict[str, Any]] = Field(default_factory=list, description="Behavioral rules to apply")
    cookies: Optional[str] = Field(None, description="Authentication cookies JSON")

class TaskExecutionResponse(BaseModel):
    """Response model for task execution"""
    success: bool = Field(..., description="Whether execution was successful")
    task_list_id: Optional[str] = Field(None, description="Generated task list ID")
    message: str = Field(..., description="Response message")
    error: Optional[str] = Field(None, description="Error message if failed")
