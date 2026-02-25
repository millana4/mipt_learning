from datetime import datetime
from typing import Dict, List, Optional

import pytest

# хранилища
tasks_db: Dict[int, dict] = {}
projects_db: Dict[int, dict] = {}
task_counter = 0


def create_task(project_id: int, title: str, deadline: datetime) -> int:
    global task_counter

    if not title or title.isspace():
        raise ValueError("Title cannot be empty")
    if deadline < datetime.now():
        raise ValueError("Deadline cannot be in the past")
    if project_id not in projects_db:
        raise ValueError("Project not found")

    task_counter += 1
    tasks_db[task_counter] = {
        "id": task_counter,
        "project_id": project_id,
        "title": title,
        "deadline": deadline,
        "hours_logged": 0.0,
        "created_at": datetime.now()
    }
    return task_counter


def track_time(task_id: int, hours: float) -> float:
    if task_id not in tasks_db:
        raise ValueError("Task not found")
    if hours <= 0:
        raise ValueError("Hours must be positive")

    tasks_db[task_id]["hours_logged"] += hours
    return tasks_db[task_id]["hours_logged"]


def calculate_invoice(hours: float, rate: float, currency: str) -> float:
    if hours < 0:
        raise ValueError("Hours cannot be negative")
    if rate <= 0:
        raise ValueError("Rate must be positive")
    if currency not in ["USD", "EUR", "RUB"]:
        raise ValueError("Unsupported currency")

    return round(hours * rate, 2)


def check_project_deadline(project_id: int) -> bool:
    if project_id not in projects_db:
        raise ValueError("Project not found")

    return datetime.now() <= projects_db[project_id]["deadline"]


def send_task_notification(email: str, task_info: dict) -> bool:
    if not email or "@" not in email or "." not in email:
        raise ValueError("Invalid email")
    if not task_info:
        raise ValueError("Task info cannot be empty")
    if not isinstance(task_info, dict) or len(task_info) == 0:
        raise ValueError("Task info cannot be empty")

    print(f"Sending notification to {email}: {task_info}")
    return True




