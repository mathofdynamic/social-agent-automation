from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from typing import List, Optional
import json

from app.models.task import TaskExecutionRequest, TaskExecutionResponse, TaskList
from app.models.rules import Rule, RuleRequest, RuleResponse, DEFAULT_RULES
from app.services.task_planner import TaskPlanner
from app.services.executor import TaskExecutor
from app.services.logger import LogService

router = APIRouter()

# Initialize services
task_planner = TaskPlanner()
task_executor = TaskExecutor()
log_service = LogService()

# Store active rules
active_rules = [Rule(**rule) for rule in DEFAULT_RULES]

@router.post("/tasks/plan", response_model=TaskExecutionResponse)
async def plan_tasks(request: TaskExecutionRequest):
    """Plan tasks from user prompt"""
    try:
        # Get active rules
        rules = [rule for rule in active_rules if rule.is_active]
        
        # Create task list
        task_list = task_planner.create_task_list(
            prompt=request.prompt,
            platforms=request.platforms,
            rules=rules
        )
        
        # Log task creation
        log_service.log_task_creation(
            task_list.id, 
            request.prompt, 
            len(task_list.tasks)
        )
        
        return TaskExecutionResponse(
            success=True,
            task_list_id=task_list.id,
            message=f"Created {len(task_list.tasks)} tasks from your prompt"
        )
        
    except Exception as e:
        log_service.log_error(str(e), "task_planning")
        return TaskExecutionResponse(
            success=False,
            message="Failed to plan tasks",
            error=str(e)
        )

@router.get("/tasks/{task_list_id}", response_model=TaskList)
async def get_task_list(task_list_id: str):
    """Get a specific task list"""
    try:
        return task_planner.get_task_list(task_list_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/tasks/{task_list_id}/status")
async def get_task_list_status(task_list_id: str):
    """Get the status of a task list including confirmation status"""
    try:
        task_list = task_planner.get_task_list(task_list_id)
        return {
            "success": True,
            "data": {
                "id": task_list.id,
                "confirmed": task_list.confirmed,
                "task_count": len(task_list.tasks),
                "created_at": task_list.created_at.isoformat() if task_list.created_at else None
            }
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/tasks/{task_list_id}/confirm")
async def confirm_task_list(task_list_id: str):
    """Confirm a task list for execution"""
    try:
        task_list = task_planner.confirm_task_list(task_list_id)
        return {"success": True, "message": "Task list confirmed"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/tasks/{task_list_id}/execute")
async def execute_task_list(task_list_id: str):
    """Execute a confirmed task list"""
    try:
        task_list = task_planner.get_task_list(task_list_id)
        
        if not task_list.confirmed:
            raise HTTPException(status_code=400, detail="Task list must be confirmed before execution")
        
        # Start execution
        success = await task_executor.start_execution(task_list)
        
        if success:
            log_service.log_execution_start(task_list_id)
            return {"success": True, "message": "Execution started"}
        else:
            return {"success": False, "message": "Failed to start execution"}
            
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/execution/status")
async def get_execution_status():
    """Get current execution status"""
    return task_executor.get_execution_status()

@router.post("/execution/stop")
async def stop_execution():
    """Stop current execution"""
    await task_executor.stop_execution()
    return {"success": True, "message": "Execution stopped"}

@router.post("/execution/pause")
async def pause_execution():
    """Pause current execution"""
    await task_executor.pause_execution()
    return {"success": True, "message": "Execution paused"}

@router.post("/execution/resume")
async def resume_execution():
    """Resume current execution"""
    await task_executor.resume_execution()
    return {"success": True, "message": "Execution resumed"}

@router.get("/execution/logs")
async def get_execution_logs():
    """Get execution logs"""
    return {"logs": task_executor.get_full_log()}

@router.get("/rules", response_model=List[Rule])
async def get_rules():
    """Get all rules"""
    return active_rules

@router.post("/rules", response_model=RuleResponse)
async def create_rule(request: RuleRequest):
    """Create a new rule"""
    try:
        import uuid
        new_rule = Rule(
            id=str(uuid.uuid4()),
            name=request.name,
            description=request.description,
            content=request.content,
            priority=request.priority,
            is_active=True,
            is_predefined=False
        )
        
        active_rules.append(new_rule)
        
        return RuleResponse(
            success=True,
            rule_id=new_rule.id,
            message="Rule created successfully"
        )
        
    except Exception as e:
        return RuleResponse(
            success=False,
            message="Failed to create rule",
            error=str(e)
        )

@router.put("/rules/{rule_id}/toggle")
async def toggle_rule(rule_id: str):
    """Toggle rule active status"""
    for rule in active_rules:
        if rule.id == rule_id:
            rule.is_active = not rule.is_active
            return {"success": True, "message": f"Rule {'activated' if rule.is_active else 'deactivated'}"}
    
    raise HTTPException(status_code=404, detail="Rule not found")

@router.delete("/rules/{rule_id}")
async def delete_rule(rule_id: str):
    """Delete a rule"""
    for i, rule in enumerate(active_rules):
        if rule.id == rule_id:
            if rule.is_predefined:
                raise HTTPException(status_code=400, detail="Cannot delete predefined rules")
            
            del active_rules[i]
            return {"success": True, "message": "Rule deleted"}
    
    raise HTTPException(status_code=404, detail="Rule not found")

@router.post("/cookies/upload")
async def upload_cookies(cookies_file: UploadFile = File(...)):
    """Upload authentication cookies"""
    try:
        content = await cookies_file.read()
        cookies_data = content.decode('utf-8')
        
        # Validate JSON
        json.loads(cookies_data)
        
        # Store cookies in browser controller
        await task_executor.browser_controller.load_cookies(cookies_data)
        
        return {"success": True, "message": "Cookies uploaded successfully"}
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload cookies: {str(e)}")

@router.get("/logs/recent")
async def get_recent_logs(lines: int = 100):
    """Get recent application logs"""
    return {"logs": log_service.get_recent_logs(lines)}

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_rules_count": len([r for r in active_rules if r.is_active])
    }
