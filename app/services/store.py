import json
import os
from pathlib import Path
from typing import Dict, Optional, List

from app.models.task import TaskList

class TaskListStore:
    def __init__(self, storage_path: str = "logs/task_lists"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, task_list_id: str) -> Path:
        return self.storage_path / f"{task_list_id}.json"

    def save(self, task_list: TaskList) -> None:
        """Saves a task list to a JSON file."""
        file_path = self._get_file_path(task_list.id)
        with open(file_path, "w") as f:
            json.dump(task_list.model_dump(), f, indent=4, default=str)

    def get(self, task_list_id: str) -> Optional[TaskList]:
        """Loads a task list from a JSON file."""
        file_path = self._get_file_path(task_list_id)
        if not file_path.exists():
            return None
        with open(file_path, "r") as f:
            data = json.load(f)
            return TaskList(**data)

    def get_all(self) -> List[TaskList]:
        """Loads all task lists from the storage directory."""
        task_lists = []
        for file_path in self.storage_path.glob("*.json"):
            with open(file_path, "r") as f:
                data = json.load(f)
                task_lists.append(TaskList(**data))
        return task_lists

    def delete(self, task_list_id: str) -> bool:
        """Deletes a task list file."""
        file_path = self._get_file_path(task_list_id)
        if file_path.exists():
            os.remove(file_path)
            return True
        return False

task_store = TaskListStore()
