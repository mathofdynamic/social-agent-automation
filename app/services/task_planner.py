import uuid
from typing import List, Dict, Any
from datetime import datetime
from loguru import logger

from app.models.task import Task, TaskList, TaskType
from app.models.rules import Rule
from app.core.ai_engine import AIEngine
from app.services.store import task_store

class TaskPlanner:
    def __init__(self):
        self.ai_engine = AIEngine()
        self.logger = logger

    def create_task_list(self, prompt: str, platforms: List[str], rules: List[Rule]) -> TaskList:
        """
        Convert a user prompt into a structured task list using AI
        """
        try:
            self.logger.info(f"Planning tasks for prompt: {prompt[:100]}...")
            
            # Process prompt with AI engine
            ai_result = self.ai_engine.process_prompt(prompt)
            
            # Extract tasks from AI result
            raw_tasks = ai_result.get("tasks", [])
            detected_platforms = ai_result.get("platforms", platforms or ["general"]) or ["general"]
            
            # Convert raw tasks to Task objects
            tasks: List[Task] = []
            for i, raw_task in enumerate(raw_tasks):
                task = Task(
                    id=str(uuid.uuid4()),
                    type=self._determine_task_type(raw_task),
                    description=raw_task.get("description", f"Task {i+1}"),
                    content=raw_task.get("content"),
                    platform=raw_task.get("platform", detected_platforms[0]),
                    metadata=raw_task.get("metadata", {})
                )
                tasks.append(task)
            
            # Create task list
            task_list = TaskList(
                id=str(uuid.uuid4()),
                tasks=tasks,
                estimated_duration=self.estimate_execution_time_from_tasks(tasks),
                platforms=detected_platforms
            )
            
            # Apply rules to content if present
            if rules:
                task_list = self.apply_rules_to_tasks(task_list, rules)
            
            # Store the task list
            task_store.save(task_list)
            
            self.logger.info(f"Created task list with {len(tasks)} tasks")
            return task_list
            
        except Exception as e:
            self.logger.error(f"Error creating task list: {str(e)}")
            raise

    def get_task_list(self, task_list_id: str) -> TaskList:
        """
        Get a task list by ID
        """
        task_list = task_store.get(task_list_id)
        if not task_list:
            raise ValueError(f"Task list {task_list_id} not found")
        return task_list

    def confirm_task_list(self, task_list_id: str) -> TaskList:
        """
        Confirm a task list for execution
        """
        task_list = self.get_task_list(task_list_id)
        task_list.confirmed = True
        task_store.save(task_list)
        self.logger.info(f"Task list {task_list_id} confirmed")
        return task_list

    def _determine_task_type(self, raw_task: Dict[str, Any]) -> TaskType:
        """
        Determine the task type based on the raw task data
        """
        task_type = raw_task.get("type", "").lower()
        if task_type in ["post", "create_post", "publish"]:
            return TaskType.POST
        elif task_type in ["comment", "reply", "respond"]:
            return TaskType.COMMENT
        elif task_type in ["like", "favorite", "heart", "react"]:
            return TaskType.LIKE
        elif task_type in ["follow", "subscribe"]:
            return TaskType.FOLLOW
        else:
            return TaskType.ENGAGE

    def apply_rules_to_tasks(self, task_list: TaskList, rules: List[Rule]) -> TaskList:
        """
        Apply behavioral rules to all tasks in the list
        """
        try:
            self.logger.info(f"Applying {len(rules)} rules to {len(task_list.tasks)} tasks")
            for task in task_list.tasks:
                if task.content:
                    modified_content = self.ai_engine.apply_rules(task.content, [r.model_dump() for r in rules])
                    task.content = modified_content
                    task.metadata["applied_rules"] = [rule.name for rule in rules if rule.is_active]
            return task_list
        except Exception as e:
            self.logger.error(f"Error applying rules to tasks: {str(e)}")
            raise

    def validate_task_list(self, task_list: TaskList) -> Dict[str, Any]:
        """
        Validate a task list and return validation results
        """
        validation_result = {"valid": True, "warnings": [], "errors": []}
        if not task_list.tasks:
            validation_result["valid"] = False
            validation_result["errors"].append("No tasks found in task list")
        for i, task in enumerate(task_list.tasks):
            if not task.description:
                validation_result["warnings"].append(f"Task {i+1} has no description")
            if task.type in [TaskType.POST, TaskType.COMMENT] and not task.content:
                validation_result["warnings"].append(f"Task {i+1} ({task.type}) has no content")
            if not task.platform:
                validation_result["warnings"].append(f"Task {i+1} has no platform specified")
        return validation_result

    def estimate_execution_time_from_tasks(self, tasks: List[Task]) -> int:
        base_times = {
            TaskType.POST: 3,
            TaskType.COMMENT: 2,
            TaskType.LIKE: 1,
            TaskType.FOLLOW: 1,
            TaskType.ENGAGE: 2
        }
        total = sum(base_times.get(t.type, 2) for t in tasks)
        return int(total + len(tasks) * 0.5)

    def estimate_execution_time(self, task_list: TaskList) -> int:
        return self.estimate_execution_time_from_tasks(task_list.tasks)
