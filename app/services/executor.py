import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
from loguru import logger

from app.models.task import Task, TaskList, TaskStatus
from app.core.browser import BrowserController
from app.api.websocket import broadcast_task_update, broadcast_execution_status, broadcast_error
from app.core.config import settings

class TaskExecutor:
    def __init__(self):
        self.browser_controller = BrowserController(
            headless=settings.browser_headless,
            timeout=settings.browser_timeout
        )
        self.is_running = False
        self.is_paused = False
        self.current_task_list: Optional[TaskList] = None
        self.current_task_index = 0
        self.execution_start_time: Optional[datetime] = None
        self.execution_logs = []
        self.logger = logger.bind(service="executor")

    async def start_execution(self, task_list: TaskList, cookies: str = None) -> bool:
        """
        Start executing a task list
        """
        try:
            if self.is_running:
                self.logger.warning("Execution already in progress")
                return False

            self.logger.info(f"Starting execution of task list: {task_list.id}")
            
            # Initialize execution state
            self.current_task_list = task_list
            self.current_task_index = 0
            self.is_running = True
            self.is_paused = False
            self.execution_start_time = datetime.now()

            # Start browser
            logger.info("Attempting to start browser...")
            browser_start_result = await self.browser_controller.start()
            if not browser_start_result:
                logger.error("Browser failed to start")
                raise Exception("Browser failed to start - check logs for details")
            logger.info("Browser started successfully")

            # Load cookies if provided
            if cookies:
                await self.browser_controller.load_cookies(cookies)

            # Broadcast execution start
            await broadcast_execution_status({
                "status": "started",
                "task_list_id": task_list.id,
                "total_tasks": len(task_list.tasks),
                "start_time": self.execution_start_time.isoformat()
            })

            # Start execution loop
            asyncio.create_task(self._execution_loop())
            
            return True

        except Exception as e:
            self.logger.error(f"Error starting execution: {str(e)}")
            self.logger.error(f"Error type: {type(e).__name__}")
            import traceback
            self.logger.error(f"Full traceback: {traceback.format_exc()}")
            await broadcast_error(str(e), "execution_start")
            return False

    async def _execution_loop(self):
        """
        Main execution loop for processing tasks
        """
        try:
            while self.is_running and self.current_task_list:
                if self.is_paused:
                    await asyncio.sleep(1)
                    continue

                if self.current_task_index >= len(self.current_task_list.tasks):
                    # All tasks completed
                    await self._complete_execution()
                    break

                # Get current task
                task = self.current_task_list.tasks[self.current_task_index]
                
                # Execute task
                await self._execute_single_task(task)
                
                # Move to next task
                self.current_task_index += 1

        except Exception as e:
            self.logger.error(f"Error in execution loop: {str(e)}")
            await broadcast_error(str(e), "execution_loop")
            await self.stop_execution()

    async def _execute_single_task(self, task: Task):
        """
        Execute a single task
        """
        try:
            self.logger.info(f"Executing task {self.current_task_index + 1}/{len(self.current_task_list.tasks)}: {task.description}")
            
            # Update task status
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.now()
            
            await broadcast_task_update(
                task.id, 
                "running", 
                f"Executing: {task.description}"
            )

            # Navigate to platform if needed
            if not await self.browser_controller.navigate_to_platform(task.platform):
                raise Exception(f"Failed to navigate to {task.platform}")

            # Execute task
            result = await self.browser_controller.execute_task(task.__dict__)
            
            if result.get("success"):
                task.status = TaskStatus.COMPLETED
                task.completed_at = datetime.now()
                await broadcast_task_update(
                    task.id, 
                    "completed", 
                    f"Completed: {task.description}"
                )
            else:
                task.status = TaskStatus.FAILED
                task.error_message = result.get("error", "Unknown error")
                await broadcast_task_update(
                    task.id, 
                    "failed", 
                    f"Failed: {task.error_message}"
                )

            # Add delay between tasks to avoid detection
            await asyncio.sleep(2)

        except Exception as e:
            self.logger.error(f"Error executing task {task.id}: {str(e)}")
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            await broadcast_task_update(
                task.id, 
                "failed", 
                f"Error: {str(e)}"
            )

    async def _complete_execution(self):
        """
        Complete the execution and cleanup
        """
        try:
            self.logger.info("Task execution completed")
            
            # Calculate execution statistics
            execution_time = (datetime.now() - self.execution_start_time).total_seconds() / 60
            completed_tasks = sum(1 for task in self.current_task_list.tasks if task.status == TaskStatus.COMPLETED)
            failed_tasks = sum(1 for task in self.current_task_list.tasks if task.status == TaskStatus.FAILED)
            
            await broadcast_execution_status({
                "status": "completed",
                "task_list_id": self.current_task_list.id,
                "execution_time": execution_time,
                "completed_tasks": completed_tasks,
                "failed_tasks": failed_tasks,
                "completion_time": datetime.now().isoformat()
            })

        except Exception as e:
            self.logger.error(f"Error completing execution: {str(e)}")
        finally:
            await self.stop_execution()

    async def pause_execution(self):
        """
        Pause the current execution
        """
        if self.is_running and not self.is_paused:
            self.is_paused = True
            self.logger.info("Execution paused")
            await broadcast_execution_status({
                "status": "paused",
                "task_list_id": self.current_task_list.id if self.current_task_list else None
            })

    async def resume_execution(self):
        """
        Resume the paused execution
        """
        if self.is_running and self.is_paused:
            self.is_paused = False
            self.logger.info("Execution resumed")
            await broadcast_execution_status({
                "status": "resumed",
                "task_list_id": self.current_task_list.id if self.current_task_list else None
            })

    async def stop_execution(self):
        """
        Stop the current execution
        """
        try:
            self.logger.info("Stopping execution")
            
            self.is_running = False
            self.is_paused = False
            
            # Stop browser
            await self.browser_controller.stop()
            
            # Update remaining tasks to cancelled
            if self.current_task_list:
                for i in range(self.current_task_index, len(self.current_task_list.tasks)):
                    task = self.current_task_list.tasks[i]
                    if task.status == TaskStatus.PENDING:
                        task.status = TaskStatus.CANCELLED
                        await broadcast_task_update(
                            task.id, 
                            "cancelled", 
                            "Task cancelled"
                        )

            await broadcast_execution_status({
                "status": "stopped",
                "task_list_id": self.current_task_list.id if self.current_task_list else None
            })

        except Exception as e:
            self.logger.error(f"Error stopping execution: {str(e)}")
        finally:
            self.current_task_list = None
            self.current_task_index = 0
            self.execution_start_time = None

    def get_execution_status(self) -> Dict[str, Any]:
        """
        Get current execution status
        """
        if not self.current_task_list:
            return {
                "is_running": False,
                "is_paused": False,
                "current_task": None,
                "progress": 0,
                "total_tasks": 0
            }

        progress = (self.current_task_index / len(self.current_task_list.tasks)) * 100 if self.current_task_list.tasks else 0
        
        return {
            "is_running": self.is_running,
            "is_paused": self.is_paused,
            "current_task": self.current_task_list.tasks[self.current_task_index] if self.current_task_index < len(self.current_task_list.tasks) else None,
            "progress": progress,
            "total_tasks": len(self.current_task_list.tasks),
            "completed_tasks": sum(1 for task in self.current_task_list.tasks if task.status == TaskStatus.COMPLETED),
            "failed_tasks": sum(1 for task in self.current_task_list.tasks if task.status == TaskStatus.FAILED),
            "execution_time": (datetime.now() - self.execution_start_time).total_seconds() / 60 if self.execution_start_time else 0
        }

    def get_full_log(self) -> List[Dict[str, Any]]:
        """
        Get full execution log
        """
        return self.execution_logs
