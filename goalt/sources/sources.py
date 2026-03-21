"""
AXN Task Measurement Source for GoaLT.

Provides task completion metrics from the AXN task system by reading
YAML files from the workspace axn/tasks directory.
"""

import os
import yaml
from datetime import datetime, date
from pathlib import Path
from typing import Any


class AXNSource:
    """
    Measures AXN task completion for goal evaluation.
    
    Reads YAML task files from: ~/.orin/workspace/axn/tasks
    
    Configuration (via goal.yaml):
        source:
          type: "axn"
          base_path: "~/.orin/workspace/axn/tasks"  # optional, defaults to this
          filters:
            stream: str - Filter by project (optional)
            status: str - Filter by status (optional, e.g., "complete", "active")
            priority: str - Filter by priority (optional)
          metric: str - "completion_rate", "completed_count", "total_count", 
                      "in_progress_count", "on_time_rate"
          scoring:
            overdue_penalty: 0.5  # multiplier for overdue tasks (0-1)
            in_progress_weight: 0.5  # weight for in-progress tasks
    """
    
    COMPLETE_STATUSES = {'complete', 'completed', 'done', 'closed'}
    ACTIVE_STATUSES = {'active', 'in_progress', 'assigned', 'working'}
    PENDING_STATUSES = {'pending', 'queued', 'backlog'}
    
    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.base_path = os.path.expanduser(
            self.config.get('base_path', '~/.orin/workspace/axn/tasks')
        )
        self.filters = self.config.get('filters', {})
        self.metric = self.config.get('metric', 'completion_rate')
        self.scoring = self.config.get('scoring', {})
        self.overdue_penalty = self.scoring.get('overdue_penalty', 0.5)
        self.in_progress_weight = self.scoring.get('in_progress_weight', 0.5)
    
    def get_value(self) -> float | None:
        """Get the metric value from AXN tasks."""
        tasks = self._get_tasks()
        
        if not tasks:
            return 0.0
        
        # Calculate based on metric
        if self.metric == "completion_rate":
            return self._calculate_completion_rate(tasks)
        elif self.metric == "completed_count":
            return sum(1 for t in tasks if self._is_complete(t))
        elif self.metric == "total_count":
            return len(tasks)
        elif self.metric == "in_progress_count":
            return sum(1 for t in tasks if self._is_active(t))
        elif self.metric == "on_time_rate":
            return self._calculate_on_time_rate(tasks)
        
        return 0.0
    
    def get_measurements(self) -> list[dict]:
        """Get detailed measurements from AXN tasks."""
        from goalt.core import Measurement
        
        tasks = self._get_tasks()
        
        if not tasks:
            return []
        
        completed = sum(1 for t in tasks if self._is_complete(t))
        active = sum(1 for t in tasks if self._is_active(t))
        pending = sum(1 for t in tasks if self._is_pending(t))
        overdue = sum(1 for t in tasks if self._is_overdue(t) and not self._is_complete(t))
        total = len(tasks)
        
        return [
            Measurement(
                name="total_tasks",
                value=total,
                unit="count",
                timestamp=datetime.now(),
            ),
            Measurement(
                name="completed_tasks",
                value=completed,
                unit="count",
                timestamp=datetime.now(),
            ),
            Measurement(
                name="active_tasks",
                value=active,
                unit="count",
                timestamp=datetime.now(),
            ),
            Measurement(
                name="pending_tasks",
                value=pending,
                unit="count",
                timestamp=datetime.now(),
            ),
            Measurement(
                name="overdue_tasks",
                value=overdue,
                unit="count",
                timestamp=datetime.now(),
            ),
            Measurement(
                name="completion_rate",
                value=self._calculate_completion_rate(tasks),
                unit="percent",
                timestamp=datetime.now(),
            ),
            Measurement(
                name="on_time_rate",
                value=self._calculate_on_time_rate(tasks),
                unit="percent",
                timestamp=datetime.now(),
            ),
        ]
    
    def _calculate_completion_rate(self, tasks: list[dict]) -> float:
        """Calculate completion rate with scoring for in-progress tasks."""
        if not tasks:
            return 0.0
        
        score = 0.0
        now = datetime.now()
        
        for task in tasks:
            # Check completion status
            if self._is_complete(task):
                score += 1.0
            elif self._is_active(task):
                # Check progress field (new format)
                progress = task.get('progress', 0)
                if progress and isinstance(progress, (int, float)):
                    score += (progress / 100.0) * self.in_progress_weight
                else:
                    # Check subtasks (old format)
                    subtasks = task.get('subtasks', [])
                    if subtasks:
                        completed_subtasks = sum(
                            1 for s in subtasks 
                            if s.get('status') in self.COMPLETE_STATUSES
                        )
                        score += (completed_subtasks / len(subtasks)) * self.in_progress_weight
                    else:
                        score += 0.25 * self.in_progress_weight  # Partial credit for active
            # Pending tasks add 0
        
        return (score / len(tasks)) * 100
    
    def _calculate_on_time_rate(self, tasks: list[dict]) -> float:
        """Calculate rate of tasks completed on time."""
        completed_on_time = 0
        completed = 0
        
        for task in tasks:
            if self._is_complete(task):
                completed += 1
                if not self._is_overdue(task):
                    completed_on_time += 1
        
        if completed == 0:
            return 0.0
        
        return (completed_on_time / completed) * 100
    
    def _is_complete(self, task: dict) -> bool:
        """Check if task is complete."""
        status = str(task.get('status', '')).lower()
        return status in self.COMPLETE_STATUSES
    
    def _is_active(self, task: dict) -> bool:
        """Check if task is active/in progress."""
        status = str(task.get('status', '')).lower()
        return status in self.ACTIVE_STATUSES
    
    def _is_pending(self, task: dict) -> bool:
        """Check if task is pending."""
        status = str(task.get('status', '')).lower()
        return status in self.PENDING_STATUSES
    
    def _is_overdue(self, task: dict) -> bool:
        """Check if task is overdue based on due_date."""
        due_date = task.get('due_date')
        if not due_date:
            return False
        
        try:
            if isinstance(due_date, str):
                due = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
            elif isinstance(due_date, date):
                due = datetime.combine(due_date, datetime.min.time())
            else:
                return False
            
            # Only consider overdue if past due date
            return datetime.now() > due
        except (ValueError, TypeError):
            return False
    
    def _get_tasks(self) -> list[dict]:
        """Get tasks from AXN task files."""
        tasks_path = Path(self.base_path)
        
        if not tasks_path.is_dir():
            return []
        
        tasks = []
        
        for filepath in tasks_path.glob('*.yaml'):
            if filepath.name.startswith('TASK'):
                try:
                    with open(filepath, 'r') as f:
                        task_data = yaml.safe_load(f)
                        if task_data and isinstance(task_data, dict):
                            if self._matches_filters(task_data):
                                tasks.append(task_data)
                except (yaml.YAMLError, IOError, PermissionError):
                    continue
        
        return tasks
    
    def _matches_filters(self, task: dict) -> bool:
        """Check if task matches configured filters."""
        # Filter by project (stream)
        if 'stream' in self.filters:
            if task.get('project') != self.filters['stream']:
                return False
        
        # Filter by status
        if 'status' in self.filters:
            status_filter = self.filters['status'].lower()
            task_status = str(task.get('status', '')).lower()
            
            if status_filter == 'complete' and not self._is_complete(task):
                return False
            elif status_filter == 'active' and not self._is_active(task):
                return False
            elif status_filter == 'pending' and not self._is_pending(task):
                return False
        
        # Filter by priority
        if 'priority' in self.filters:
            priority_filter = self.filters['priority']
            task_priority = str(task.get('priority', ''))
            # Handle both P1, P2 format and numeric
            if priority_filter != task_priority:
                return False
        
        return True
    
    def to_dict(self) -> dict:
        return {
            'source_type': 'axn',
            'base_path': self.base_path,
            'filters': self.filters,
            'metric': self.metric,
            'scoring': self.scoring,
        }


def create_axn_source(config: dict) -> AXNSource:
    """Factory function to create AXN measurement source."""
    return AXNSource(config)


__all__ = ['AXNSource', 'create_axn_source']
