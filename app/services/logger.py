import json
from datetime import datetime
from typing import List, Dict, Any
from loguru import logger
import os

class LogService:
    """Service for managing application logs"""
    
    def __init__(self, log_file: str = "logs/social_agent.log"):
        self.log_file = log_file
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup loguru logging configuration"""
        # Create logs directory if it doesn't exist
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
        
        # Configure loguru
        logger.remove()  # Remove default handler
        
        # Add console handler
        logger.add(
            lambda msg: print(msg, end=""),
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            level="INFO"
        )
        
        # Add file handler
        logger.add(
            self.log_file,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            level="DEBUG",
            rotation="10 MB",
            retention="7 days"
        )
    
    def log_task_creation(self, task_list_id: str, prompt: str, task_count: int):
        """Log task list creation"""
        logger.info(f"Task list created: {task_list_id} with {task_count} tasks from prompt: {prompt[:100]}...")
    
    def log_task_execution(self, task_list_id: str, task_id: str, task_type: str, platform: str):
        """Log task execution"""
        logger.info(f"Executing task {task_id} ({task_type}) on {platform} for task list {task_list_id}")
    
    def log_task_completion(self, task_id: str, success: bool, error: str = None):
        """Log task completion"""
        if success:
            logger.info(f"Task {task_id} completed successfully")
        else:
            logger.error(f"Task {task_id} failed: {error}")
    
    def log_execution_start(self, task_list_id: str):
        """Log execution start"""
        logger.info(f"Started execution of task list {task_list_id}")
    
    def log_execution_end(self, task_list_id: str, success_count: int, total_count: int):
        """Log execution end"""
        logger.info(f"Completed execution of task list {task_list_id}: {success_count}/{total_count} tasks successful")
    
    def log_error(self, error: str, context: str = None):
        """Log error"""
        if context:
            logger.error(f"Error in {context}: {error}")
        else:
            logger.error(f"Error: {error}")
    
    def log_browser_action(self, action: str, platform: str, success: bool):
        """Log browser actions"""
        if success:
            logger.info(f"Browser action '{action}' on {platform} completed successfully")
        else:
            logger.warning(f"Browser action '{action}' on {platform} failed")
    
    def get_recent_logs(self, lines: int = 100) -> List[str]:
        """Get recent log entries"""
        try:
            with open(self.log_file, 'r') as f:
                all_lines = f.readlines()
                return all_lines[-lines:] if len(all_lines) > lines else all_lines
        except FileNotFoundError:
            return []
    
    def export_logs(self, start_date: datetime = None, end_date: datetime = None) -> List[Dict[str, Any]]:
        """Export logs as structured data"""
        logs = []
        try:
            with open(self.log_file, 'r') as f:
                for line in f:
                    try:
                        # Parse log line (simplified)
                        if "|" in line:
                            parts = line.strip().split(" | ")
                            if len(parts) >= 4:
                                timestamp_str = parts[0]
                                level = parts[1]
                                message = " | ".join(parts[3:])
                                
                                # Parse timestamp
                                try:
                                    timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                                    
                                    # Filter by date if specified
                                    if start_date and timestamp < start_date:
                                        continue
                                    if end_date and timestamp > end_date:
                                        continue
                                    
                                    logs.append({
                                        "timestamp": timestamp.isoformat(),
                                        "level": level.strip(),
                                        "message": message
                                    })
                                except ValueError:
                                    continue
                    except Exception:
                        continue
        except FileNotFoundError:
            pass
        
        return logs
