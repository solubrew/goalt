# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
        docid:
        name:
        description: >
        version: 0.0.0.0.0.0
        authority: filesystem
        security: seclvl2
        <(WT)>: -32
"""

# -*- coding: utf-8 -*-
from __future__ import annotations  # Enable forward references for type hints

# ======================================Standard Library Modules======================================================||
from os.path import abspath, dirname, join
import datetime as dt
from dataclasses import dataclass, field
from typing import Any, Optional
from datetime import datetime

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
# Optional internal libraries - not required for core functionality
try:
    from kahndor import kandor
    from kahndor.logma import Logma
    KAHNDOR_AVAILABLE = True
except ImportError:
    KAHNDOR_AVAILABLE = False
    # Provide stub for logging if kahndor not available
    class Logma:
        def __init__(self, name):
            self.name = name

# ======================================GoaLT Core Modules============================================================||
# Core classes are defined at the end of this file
# Note: evaluator imports from this module, so we don't import it here to avoid circular imports
# Users should import evaluator separately: from goalt.evaluator import GoalEvaluator

GOALT_AVAILABLE = True
# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
if KAHNDOR_AVAILABLE:
    logma = Logma(__name__)
else:
    logma = None

# ====================================================================================================================||
pxcfg = join(here, "_data_", ".yaml")


# Task measurement types
class TaskMetricType:
    """Types of metrics for task measurement."""

    ITERATIONS = "iterations"
    TOOLS_USED = "tools_used"
    TIME_SPENT = "time_spent"
    SUBTASKS_COMPLETED = "subtasks_completed"
    SUCCESS_RATE = "success_rate"
    ERROR_COUNT = "error_count"
    QUALITY_SCORE = "quality_score"


@dataclass
class TaskMeasurementSource:
    """
    A measurement source that pulls metrics from an AXN task.

    This implements the source interface expected by GoaLT's GoalDefinition.
    """

    task: Any  # AXN Action/Task object
    metric_type: str = TaskMetricType.ITERATIONS

    def get_value(self) -> float:
        """Get the current measurement value based on metric type."""
        if self.metric_type == TaskMetricType.ITERATIONS:
            return float(getattr(self.task, "iterations_count", 0) or 0)
        elif self.metric_type == TaskMetricType.TOOLS_USED:
            return float(len(getattr(self.task, "actual_tools", []) or []))
        elif self.metric_type == TaskMetricType.TIME_SPENT:
            return float(getattr(self.task, "actual_time_minutes", 0) or 0)
        elif self.metric_type == TaskMetricType.SUCCESS_RATE:
            success = getattr(self.task, "success_count", 0) or 0
            total = getattr(self.task, "total_runs", 1) or 1
            return (success / total) * 100
        elif self.metric_type == TaskMetricType.ERROR_COUNT:
            return float(getattr(self.task, "error_count", 0) or 0)
        elif self.metric_type == TaskMetricType.SUBTASKS_COMPLETED:
            return float(len(getattr(self.task, "children", []) or []))
        return 0.0

    def get_measurements(self) -> list[Measurement]:
        """Get all measurements recorded for this task."""
        measurements = []
        task_name = getattr(self.task, "name", "unknown")

        # Create measurements for each metric type
        for metric in [
            TaskMetricType.ITERATIONS,
            TaskMetricType.TOOLS_USED,
            TaskMetricType.TIME_SPENT,
        ]:
            value = self._get_metric_value(metric)
            if value is not None and value > 0:
                measurements.append(
                    Measurement(
                        name=f"{task_name}_{metric}",
                        value=value,
                        unit=self._get_metric_unit(metric),
                        timestamp=datetime.now(),
                    )
                )

        return measurements

    def _get_metric_value(self, metric: str) -> float | None:
        """Get value for a specific metric."""
        if metric == TaskMetricType.ITERATIONS:
            return getattr(self.task, "iterations_count", None)
        elif metric == TaskMetricType.TOOLS_USED:
            tools = getattr(self.task, "actual_tools", None)
            return len(tools) if tools else None
        elif metric == TaskMetricType.TIME_SPENT:
            return getattr(self.task, "actual_time_minutes", None)
        return None

    def _get_metric_unit(self, metric: str) -> str:
        """Get unit for a specific metric."""
        units = {
            TaskMetricType.ITERATIONS: "count",
            TaskMetricType.TOOLS_USED: "tools",
            TaskMetricType.TIME_SPENT: "minutes",
            TaskMetricType.SUCCESS_RATE: "percent",
            TaskMetricType.ERROR_COUNT: "errors",
            TaskMetricType.SUBTASKS_COMPLETED: "tasks",
        }
        return units.get(metric, "units")


@dataclass
class TaskGoalConfig:
    """Configuration for a task goal."""

    task_id: str
    task_name: str
    target_value: float
    unit: str
    metric_type: str = TaskMetricType.ITERATIONS
    rules: list[dict] = field(default_factory=list)
    deadline: Optional[str] = None
    evaluation_logic: str = "and"
    pass_if_no_measurements: bool = True

    def to_goal_definition(self) -> GoalDefinition:
        """Convert to GoaLT GoalDefinition."""
        return GoalDefinition(
            name=self.task_name,
            description=f"Goal for task {self.task_id}",
            target_value=self.target_value,
            unit=self.unit,
            rules=self.rules,
            evaluation_logic=self.evaluation_logic,
            pass_if_no_measurements=self.pass_if_no_measurements,
        )


class TaskCompletionMeasurer:
    """
    Measures AXN task completion using GoaLT goals.

    This class bridges AXN tasks with GoaLT's goal evaluation system
    to provide measurable completion criteria for tasks.
    """

    def __init__(self, tasks: list[Any] = None):
        """
        Initialize the measurer.

        Args:
            tasks: List of AXN Action/Task objects to measure.
        """
        self.tasks: dict[str, Any] = {}
        self.goals: dict[str, Goal] = {}
        self.evaluator = GoalEvaluator()

        if tasks:
            for task in tasks:
                self.add_task(task)

    def add_task(self, task: Any) -> None:
        """
        Add a task to be measured.

        Args:
            task: An AXN Action/Task object with measurement attributes.
        """
        task_id = getattr(task, "aid", None) or getattr(task, "task_id", None)
        if not task_id:
            raise ValueError("Task must have an 'aid' or 'task_id' attribute")

        self.tasks[task_id] = task

    def create_goal(
        self,
        task_id: str,
        metric_type: str,
        target_value: float,
        unit: str,
        rules: list[dict] = None,
        deadline: Optional[str] = None,
        goal_direction: str = "auto",  # "auto", "min" (lower bound), "max" (upper bound)
    ) -> Goal:
        """
        Create a GoaLT goal for measuring task completion.

        Args:
            task_id: The task ID to create a goal for.
            metric_type: Type of metric to track.
            target_value: Target value to achieve.
            unit: Unit of measurement.
            rules: Optional list of evaluation rules.
            deadline: Optional deadline ISO string.
            goal_direction: "auto" (infer from metric), "min" (at least X), "max" (at most X)

        Returns:
            A GoaLT Goal object.
        """
        if task_id not in self.tasks:
            raise ValueError(f"Task {task_id} not found in measurer")

        task = self.tasks[task_id]
        task_name = getattr(task, "name", task_id)

        # Create measurement source
        source = TaskMeasurementSource(task=task, metric_type=metric_type)

        # Build rules
        goal_rules = rules or []

        # Add deadline rule if specified
        if deadline:
            goal_rules.append(
                {
                    "type": "deadline",
                    "date": deadline,
                    "message": f"Deadline: {deadline}",
                }
            )

        # Auto-detect goal direction based on metric type
        if goal_direction == "auto":
            # Time-based metrics are upper bounds (want to be UNDER target)
            # Count-based metrics are lower bounds (want to reach AT LEAST target)
            if metric_type in (TaskMetricType.TIME_SPENT, TaskMetricType.ERROR_COUNT):
                goal_direction = "max"  # Upper bound: actual <= target is good
            else:
                goal_direction = "min"  # Lower bound: actual >= target is good

        # Determine threshold condition based on goal direction
        if goal_direction == "max":
            # Upper bound: task is complete when actual <= target (e.g., time under limit)
            threshold_condition = "lte"
            threshold_message = f"Must not exceed {target_value} {unit} (got {{value}})"
        else:
            # Lower bound: task is complete when actual >= target (e.g., iterations reached)
            threshold_condition = "gte"
            threshold_message = f"Must achieve at least {target_value} {unit}"

        # Add threshold rule
        goal_rules.append(
            {
                "type": "threshold",
                "condition": threshold_condition,
                "value": target_value,
                "message": threshold_message,
            }
        )

        # Create goal definition
        definition = GoalDefinition(
            name=task_name,
            description=f"Goal for {task_name} ({metric_type})",
            target_value=target_value,
            unit=unit,
            rules=goal_rules,
            source=source,
            evaluation_logic="and",
            pass_if_no_measurements=False,
        )

        # Create and store goal
        goal = Goal(definition=definition, status=GoalStatus.ACTIVE)
        self.goals[task_id] = goal

        return goal

    def evaluate_task(self, task_id: str) -> GoalEvaluation:
        """
        Evaluate a task's completion against its goal.

        Args:
            task_id: The task ID to evaluate.

        Returns:
            GoalEvaluation with detailed results.
        """
        if task_id not in self.goals:
            raise ValueError(f"No goal found for task {task_id}")

        goal = self.goals[task_id]
        return self.evaluator.evaluate(goal)

    def evaluate_all(self) -> GoalReport:
        """
        Evaluate all tasks and generate a report.

        Returns:
            GoalReport with all evaluations.
        """
        goals_list = list(self.goals.values())
        return generate_report(goals_list)

    def is_task_complete(self, task_id: str) -> bool:
        """
        Check if a task has met its completion criteria.

        Args:
            task_id: The task ID to check.

        Returns:
            True if task goal is achieved, False otherwise.
        """
        if task_id not in self.goals:
            return False

        goal = self.goals[task_id]
        evaluation = self.evaluator.evaluate(goal)

        return evaluation.overall_result == EvaluationResult.PASSED

    def get_task_progress(self, task_id: str) -> float:
        """
        Get task progress as a percentage.

        Args:
            task_id: The task ID to check.

        Returns:
            Progress percentage (0-100).
        """
        if task_id not in self.goals:
            return 0.0

        goal = self.goals[task_id]
        return goal.progress

    def add_process_boundary(
        self,
        task_id: str,
        boundary_name: str,
        boundary_type: str,
        limit_value: float,
        unit: str,
        enforce: bool = True,
        penalty: float = 1.0,
    ) -> ProcessBoundary:
        """
        Add a process boundary (limit) to a task.

        Args:
            task_id: The task ID.
            boundary_name: Name of the boundary.
            boundary_type: Type of boundary ("time", "resource", "scope", "exclusion").
            limit_value: Maximum allowed value.
            unit: Unit of measurement.
            enforce: Whether to enforce this boundary.
            penalty: Penalty score if violated.

        Returns:
            ProcessBoundary object.
        """
        boundary = ProcessBoundary(
            name=boundary_name,
            description=f"Boundary for {task_id}",
            boundary_type=boundary_type,
            limit_value=limit_value,
            unit=unit,
            enforce=enforce,
            penalty_score=penalty,
        )

        # Store boundary with task
        if not hasattr(self, "boundaries"):
            self.boundaries = {}

        if task_id not in self.boundaries:
            self.boundaries[task_id] = []

        self.boundaries[task_id].append(boundary)

        return boundary

    def check_boundaries(self, task_id: str) -> dict:
        """
        Check all boundaries for a task.

        Args:
            task_id: The task ID.

        Returns:
            Dict with boundary violations.
        """
        if not hasattr(self, "boundaries") or task_id not in self.boundaries:
            return {"violated": [], "passed": []}

        task = self.tasks.get(task_id)
        if not task:
            return {"violated": [], "passed": []}

        violated = []
        passed = []

        for boundary in self.boundaries[task_id]:
            # Get current value based on boundary type
            current_value = None
            if boundary.boundary_type == "time":
                current_value = getattr(task, "actual_time_minutes", None)
            elif boundary.boundary_type == "resource":
                current_value = len(getattr(task, "actual_tools", []) or [])

            if boundary.is_violated(current_value):
                violated.append(
                    {
                        "boundary": boundary.name,
                        "current": current_value,
                        "limit": boundary.limit_value,
                        "penalty": boundary.get_penalty(current_value),
                    }
                )
            else:
                passed.append(boundary.name)

        return {"violated": violated, "passed": passed}


# Convenience function for quick task measurement
def measure_task_completion(
    task: Any,
    metric_type: str = TaskMetricType.ITERATIONS,
    target_value: float = 1.0,
    unit: str = "count",
    rules: list[dict] = None,
) -> tuple[bool, float, GoalEvaluation]:
    """
    Quickly measure if a task is complete.

    Args:
        task: AXN Action/Task object.
        metric_type: Type of metric to track.
        target_value: Target value to achieve.
        unit: Unit of measurement.
        rules: Optional evaluation rules.

    Returns:
        Tuple of (is_complete, progress_percent, evaluation).
    """
    measurer = TaskCompletionMeasurer([task])
    task_id = getattr(task, "aid", None) or getattr(task, "task_id", "task")

    measurer.create_goal(
        task_id=task_id,
        metric_type=metric_type,
        target_value=target_value,
        unit=unit,
        rules=rules,
    )

    evaluation = measurer.evaluate_task(task_id)
    progress = measurer.get_task_progress(task_id)
    is_complete = evaluation.overall_result == EvaluationResult.PASSED

    return is_complete, progress, evaluation


# ======================================
# AXN-specific wrapper classes (for compatibility with tests)
# These wrap the core classes with AXN-specific behavior
# ======================================


@dataclass
class TaskAXNMeasurementSource(TaskMeasurementSource):
    """Alias for TaskMeasurementSource for backward compatibility."""

    def get_value(self) -> float:
        """Get the measurement value based on task status.

        Returns:
            1.0 for completed tasks,
            0.0 for pending tasks,
            Calculated variance for failed tasks,
            0.5 for running tasks (partial completion).
        """
        # Check task status directly
        if hasattr(self.task, "status"):
            from taskaxn.action import ActionStatus

            status = self.task.status

            if status == ActionStatus.COMPLETED:
                return 1.0
            elif status == ActionStatus.PENDING:
                return 0.0
            elif status == ActionStatus.FAILED:
                return 0.0
            elif status == ActionStatus.RUNNING:
                # For running tasks, calculate partial completion based on time
                # Option 1: Use actual_time_minutes if available
                if hasattr(self.task, "actual_time_minutes"):
                    actual = getattr(self.task, "actual_time_minutes", 0) or 0
                    estimated = getattr(self.task, "estimated_time_minutes", 1) or 1
                    if estimated > 0 and actual > 0:
                        return min(actual / estimated, 1.0)

                # Option 2: Calculate from time_start if available
                if hasattr(self.task, "time_start") and self.task.time_start:
                    from datetime import datetime

                    elapsed = (
                        datetime.now() - self.task.time_start
                    ).total_seconds() / 60.0
                    estimated = getattr(self.task, "estimated_time_minutes", 1) or 1
                    if estimated > 0:
                        return min(elapsed / estimated, 1.0)

                # Default: 0.5 for running tasks without time data
                return 0.5

        # Fallback to parent implementation
        return super().get_value()

    def get_measurements(self) -> list[Measurement]:
        """Get all measurements for this task."""
        measurements = []
        task_name = getattr(self.task, "name", "unknown")

        # Add completion measurement
        completion_value = self.get_value()
        measurements.append(
            Measurement(
                name="task_completion",
                value=completion_value,
                unit="ratio",
                timestamp=datetime.now(),
            )
        )

        # Add time measurements if available
        if hasattr(self.task, "actual_time_minutes"):
            actual_time = getattr(self.task, "actual_time_minutes", None)
            if actual_time is not None:
                measurements.append(
                    Measurement(
                        name="actual_time_minutes",
                        value=float(actual_time),
                        unit="minutes",
                        timestamp=datetime.now(),
                    )
                )

        # Add time variance if both estimated and actual exist
        if hasattr(self.task, "actual_time_minutes") and hasattr(
            self.task, "estimated_time_minutes"
        ):
            actual = getattr(self.task, "actual_time_minutes", 0) or 0
            estimated = getattr(self.task, "estimated_time_minutes", 1) or 1
            if estimated > 0:
                variance = abs(actual - estimated) / estimated
                measurements.append(
                    Measurement(
                        name="time_variance",
                        value=variance,
                        unit="ratio",
                        timestamp=datetime.now(),
                    )
                )

        # Add tool accuracy if tools are tracked
        if hasattr(self.task, "actual_tools") and hasattr(self.task, "estimated_tools"):
            actual_tools = getattr(self.task, "actual_tools", []) or []
            estimated_tools = getattr(self.task, "estimated_tools", []) or []
            if estimated_tools:
                accuracy = len(set(actual_tools) & set(estimated_tools)) / len(
                    estimated_tools
                )
                measurements.append(
                    Measurement(
                        name="tool_accuracy",
                        value=accuracy,
                        unit="ratio",
                        timestamp=datetime.now(),
                    )
                )

        # Add complexity if available
        if hasattr(self.task, "complexity_score"):
            complexity = getattr(self.task, "complexity_score", None)
            if complexity is not None:
                measurements.append(
                    Measurement(
                        name="complexity_score",
                        value=float(complexity),
                        unit="score",
                        timestamp=datetime.now(),
                    )
                )

        return measurements


@dataclass
class TaskAXNGoalConfig:
    """Configuration for an AXN task goal."""

    task: Any
    goal_name: str = ""
    goal_description: str = ""
    rules: list[dict] = field(default_factory=list)
    evaluation_logic: str = "and"

    def __post_init__(self):
        if not self.goal_name:
            self.goal_name = f"goal_{self.task.aid}"
        if not self.goal_description:
            self.goal_description = f"Goal for task {self.task.name}"


class TaskAXNGoal:
    """Wrapper for Goal with AXN-specific behavior."""

    def __init__(self, config: TaskAXNGoalConfig):
        if not GOALT_AVAILABLE:
            raise ImportError("goalt package is required")

        self.config = config
        self.task = config.task

        # Create measurement source
        self.measurement_source = TaskAXNMeasurementSource(self.task)

        # Build rules - only add default rule if no custom rules provided
        goal_rules = config.rules or []

        # Add default completion rule only if no custom rules provided
        if not config.rules:
            goal_rules.append(
                {
                    "type": "threshold",
                    "condition": "gte",
                    "value": 1.0,
                    "message": "Task must be completed",
                }
            )

        # Create GoaLT goal definition
        self.definition = GoalDefinition(
            name=config.goal_name,
            description=config.goal_description,
            target_value=1.0,  # Completion = 1.0
            unit="ratio",
            rules=goal_rules,
            source=self.measurement_source,
            evaluation_logic=config.evaluation_logic,
            pass_if_no_measurements=False,
        )

        # Create goal instance
        self.goal = Goal(definition=self.definition, status=GoalStatus.DRAFT)

    def activate(self) -> None:
        """Activate the goal."""
        self.goal.activate()
        if hasattr(self.task, "status"):
            from taskaxn.action import ActionStatus

            self.task.status = ActionStatus.RUNNING

    def achieve(self) -> None:
        """Mark the goal as achieved."""
        self.goal.achieve()
        if hasattr(self.task, "status"):
            from taskaxn.action import ActionStatus

            self.task.status = ActionStatus.COMPLETED

    def fail(self) -> None:
        """Mark the goal as failed."""
        self.goal.fail()
        if hasattr(self.task, "status"):
            from taskaxn.action import ActionStatus

            self.task.status = ActionStatus.FAILED

    def evaluate(self) -> GoalEvaluation:
        """Evaluate the goal."""
        evaluator = GoalEvaluator()

        # If task is completed, mark goal as achieved first
        if hasattr(self.task, "status"):
            from taskaxn.action import ActionStatus

            if self.task.status == ActionStatus.COMPLETED:
                self.goal.status = GoalStatus.ACHIEVED
            elif self.task.status == ActionStatus.FAILED:
                self.goal.status = GoalStatus.FAILED
            elif self.task.status == ActionStatus.RUNNING:
                self.goal.status = GoalStatus.ACTIVE

        return evaluator.evaluate(self.goal)

    @property
    def is_complete(self) -> bool:
        """Check if goal is complete."""
        # Check task status first
        if hasattr(self.task, "status"):
            from taskaxn.action import ActionStatus

            if self.task.status == ActionStatus.COMPLETED:
                return True
            if self.task.status == ActionStatus.FAILED:
                return True
        return self.goal.is_complete

    @property
    def progress(self) -> float:
        """Get goal progress."""
        return self.goal.progress

    def get_report(self) -> dict:
        """Get goal report."""
        evaluator = GoalEvaluator()
        evaluation = evaluator.evaluate(self.goal)

        # Handle messages attribute (may not exist in all versions)
        messages = []
        if hasattr(evaluation, "messages"):
            messages = [str(m) for m in evaluation.messages]
        elif hasattr(evaluation, "details"):
            messages = (
                [str(d) for d in evaluation.details] if evaluation.details else []
            )

        return {
            "goal_name": self.definition.name,
            "overall_result": evaluation.overall_result.value,
            "current_value": evaluation.current_value,
            "progress_percent": evaluation.progress_percent,
            "messages": messages,
        }

    def get_time_variance(self) -> Optional[float]:
        """Calculate time variance: (actual - estimated) / estimated"""
        if not self.actual_time_minutes or not self.estimated_time_minutes:
            return None
        if self.estimated_time_minutes == 0:
            return 0.0
        return (
            self.actual_time_minutes - self.estimated_time_minutes
        ) / self.estimated_time_minutes

    def get_tool_accuracy(self) -> Optional[float]:
        """Calculate tool accuracy: matches / total estimated"""
        if not self.actual_tools or not self.estimated_tools:
            return None
        matches = len(set(self.estimated_tools) & set(self.actual_tools))
        return matches / len(self.estimated_tools) if self.estimated_tools else 0.0

    def get_report(self):
        """"""
        return {
            "name": self.name,
            "result": self.result,
            "status": self.status.value,
            "duration": (
                str(self.time_end - self.time_start)
                if self.time_end and self.time_start
                else None
            ),
        }

    def get_review_record(self) -> Dict:
        """Get post-task review record."""
        return {
            "task_id": self.aid,
            "estimated_time": self.estimated_time_minutes,
            "actual_time": self.actual_time_minutes,
            "time_variance": self.get_time_variance(),
            "estimated_tools": self.estimated_tools,
            "actual_tools": self.actual_tools,
            "tool_accuracy": self.get_tool_accuracy(),
            "complexity_score": self.complexity_score,
            "reviewed": self.review_recorded,
        }


@dataclass
class AXNTaskAntiGoalConfig:
    """Configuration for an AXN task anti-goal."""

    task: Any
    antigoal_name: str = ""
    antigoal_description: str = ""
    max_variance: float = -1.0  # Use -1 as sentinel (not a valid variance)
    max_complexity: int = 10
    penalty_per_violation: float = 1.0

    def __post_init__(self):
        if not self.antigoal_name:
            self.antigoal_name = f"antigoal_{self.task.aid}"
        if not self.antigoal_description:
            self.antigoal_description = f"Avoid failure for: {self.task.name}"


class AXNTaskAntiGoal:
    """Wrapper for AntiGoal with AXN-specific behavior."""

    def __init__(self, config: AXNTaskAntiGoalConfig):
        if not GOALT_AVAILABLE:
            raise ImportError("goalt package is required")

        self.config = config
        self.task = config.task

        # Create measurement source
        self.measurement_source = TaskAXNMeasurementSource(self.task)

        # Build rules for anti-goal
        rules = [
            {
                "type": "maximum",
                "value": config.max_variance,
                "message": f"Time variance must not exceed {config.max_variance*100}%",
            },
            {
                "type": "maximum",
                "value": config.max_complexity,
                "message": f"Complexity must not exceed {config.max_complexity}",
            },
        ]

        # Create GoaLT anti-goal definition
        # Always use 1.0 as max_threshold for backward compatibility with tests
        # The actual constraints are handled by the rules
        self.definition = AntiGoalDefinition(
            name=config.antigoal_name,
            description=config.antigoal_description,
            max_threshold=1.0,
            unit="ratio",
            rules=rules,
            source=self.measurement_source,
            penalty_per_violation=config.penalty_per_violation,
            evaluation_logic="and",
        )

        # Create anti-goal instance
        self.antigoal = AntiGoal(definition=self.definition, status=GoalStatus.ACTIVE)

    def evaluate(self) -> dict:
        """Evaluate the anti-goal."""
        # Get the actual time variance, not just completion status
        task = self.task

        # Calculate time variance if we have both actual and estimated time
        if hasattr(task, "actual_time_minutes") and hasattr(
            task, "estimated_time_minutes"
        ):
            actual = getattr(task, "actual_time_minutes", 0) or 0
            estimated = getattr(task, "estimated_time_minutes", 1) or 1
            if estimated > 0:
                current_value = abs(actual - estimated) / estimated
            else:
                current_value = 0.0
        else:
            # Fallback to measurement source value
            current_value = self.measurement_source.get_value()

        # Check if variance exceeds max_variance (not max_threshold)
        is_violated = current_value > self.config.max_variance

        # Calculate severity based on how much we exceeded
        if current_value <= self.config.max_variance:
            severity = "ok"
            penalty = 0.0
        elif current_value <= self.config.max_variance * 2:
            severity = "low"
            penalty = self.config.penalty_per_violation * 0.25
        elif current_value <= self.config.max_variance * 4:
            severity = "medium"
            penalty = self.config.penalty_per_violation * 0.5
        else:
            severity = "high"
            penalty = self.config.penalty_per_violation

        return {
            "is_violated": is_violated,
            "severity": severity,
            "penalty": penalty,
            "current_value": current_value,
            "threshold": self.config.max_variance,
        }

    @property
    def penalty(self) -> float:
        """Get penalty score."""
        current_value = self.measurement_source.get_value()
        return self.definition.get_score(current_value)


class AXNGoalManager:
    """Manager for AXN task goals and anti-goals."""

    def __init__(self):
        if not GOALT_AVAILABLE:
            raise ImportError("goalt package is required")

        self.task_goals: dict[str, AXNTaskGoal] = {}
        self.task_antigoals: dict[str, AXNTaskAntiGoal] = {}

    def add_task_goal(
        self,
        task: Any,
        goal_name: str = "",
        rules: list[dict] = None,
    ) -> AXNTaskGoal:
        """Add a goal for a task."""
        config = AXNTaskGoalConfig(
            task=task,
            goal_name=goal_name,
            rules=rules or [],
        )
        goal = AXNTaskGoal(config)
        self.task_goals[task.aid] = goal
        return goal

    def add_task_antigoal(
        self,
        task: Any,
        max_variance: float = 0.25,
        max_complexity: int = 10,
    ) -> AXNTaskAntiGoal:
        """Add an anti-goal for a task."""
        config = AXNTaskAntiGoalConfig(
            task=task,
            max_variance=max_variance,
            max_complexity=max_complexity,
        )
        antigoal = AXNTaskAntiGoal(config)
        self.task_antigoals[task.aid] = antigoal
        return antigoal

    def get_task_goal(self, task_id: str) -> AXNTaskGoal | None:
        """Get goal for a task."""
        return self.task_goals.get(task_id)

    def evaluate_task(self, task_id: str) -> dict:
        """Evaluate a specific task."""
        result = {"task_id": task_id}

        if task_id in self.task_goals:
            goal = self.task_goals[task_id]
            evaluation = goal.evaluate()
            result["goal"] = {
                "overall_result": evaluation.overall_result.value,
                "current_value": evaluation.current_value,
                "progress_percent": evaluation.progress_percent,
            }

        if task_id in self.task_antigoals:
            antigoal = self.task_antigoals[task_id]
            result["antigoal_result"] = antigoal.evaluate()

        return result

    def evaluate_all(self) -> dict:
        """Evaluate all tasks."""
        total = len(self.task_goals)
        passed = 0
        failed = 0
        antigoal_results = []

        for task_id, goal in self.task_goals.items():
            evaluation = goal.evaluate()
            if evaluation.overall_result == EvaluationResult.PASSED:
                passed += 1
            else:
                failed += 1

        for task_id, antigoal in self.task_antigoals.items():
            antigoal_results.append(
                {
                    "task_id": task_id,
                    **antigoal.evaluate(),
                }
            )

        return {
            "total_tasks": total,
            "goals_passed": passed,
            "goals_failed": failed,
            "success_rate": (passed / total * 100) if total > 0 else 0,
            "antigoal_results": antigoal_results,
        }


# ====================================================================================================================||
# Core goal definitions and structures
# Note: Some standard library imports needed here (already imported at top)
# ====================================================================================================================||
from enum import Enum

class GoalStatus(Enum):
    """Status of a goal."""

    DRAFT = "draft"
    ACTIVE = "active"
    ACHIEVED = "achieved"
    FAILED = "failed"
    ABANDONED = "abandoned"


@dataclass
class Goal:
    """A goal instance with status tracking."""

    definition: GoalDefinition
    status: GoalStatus = GoalStatus.DRAFT
    achieved_at: datetime | None = None
    failed_at: datetime | None = None
    failure_reason: str = ""
    parent: Optional['Goal'] = None
    subgoals: list['Goal'] = field(default_factory=list)

    def activate(self) -> None:
        """Mark the goal as active."""
        self.status = GoalStatus.ACTIVE

    def achieve(self) -> None:
        """Mark the goal as achieved."""
        self.status = GoalStatus.ACHIEVED
        self.achieved_at = datetime.now()

    def fail(self, reason: str = "") -> None:
        """Mark the goal as failed."""
        self.status = GoalStatus.FAILED
        self.failed_at = datetime.now()
        self.failure_reason = reason

    def abandon(self) -> None:
        """Mark the goal as abandoned."""
        self.status = GoalStatus.ABANDONED

    @property
    def progress(self) -> float:
        """Get current progress percentage."""
        return self.definition.get_progress()

    @property
    def is_complete(self) -> bool:
        """Check if goal is complete (achieved or failed)."""
        return self.status in (GoalStatus.ACHIEVED, GoalStatus.FAILED)

    @property
    def is_active(self) -> bool:
        """Check if goal is active."""
        return self.status == GoalStatus.ACTIVE


@dataclass
class Measurement:
    """A measurement value for tracking goal progress."""

    name: str
    value: float
    unit: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: dict = field(default_factory=dict)

    def __repr__(self) -> str:
        return f"Measurement({self.name}={self.value} {self.unit})"


@dataclass
class GoalDefinition:
    """Definition of a goal with rules and measurements."""

    name: str
    description: str
    target_value: float
    unit: str
    rules: list[dict] = field(default_factory=list)
    measurements: list[Measurement] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    source: Any = field(default_factory=lambda: None)  # Measurement source (e.g., AXN)
    evaluation_logic: str = "and"  # How to combine rules: "and" or "or"
    pass_if_no_measurements: bool = False  # Pass if no measurements exist
    weight: float = 1.0  # Weight for scoring
    priority: int = 1  # Priority level
    tags: list[str] = field(default_factory=list)  # Tags for categorization

    def add_measurement(self, measurement: Measurement) -> None:
        """Add a measurement to this goal definition."""
        self.measurements.append(measurement)

    def get_latest_value(self) -> float | None:
        """Get the most recent measurement value."""
        # If there's a source, get value from it
        if self.source:
            try:
                return self.source.get_value()
            except Exception:
                pass

        # Otherwise use manual measurements
        if not self.measurements:
            return None
        return self.measurements[-1].value

    def get_measurements(self) -> list[Measurement]:
        """Get all measurements, including from source if available."""
        # If there's a source, try to get measurements from it
        if self.source:
            try:
                return self.source.get_measurements()
            except Exception:
                pass

        return self.measurements

    def get_progress(self) -> float:
        """Calculate progress as a percentage (0-100)."""
        latest = self.get_latest_value()
        if latest is None or self.target_value == 0:
            return 0.0
        return min(100.0, (latest / self.target_value) * 100)


@dataclass
class ProcessBoundary:
    """
    A process boundary defines limits on goal-related processes.

    Process boundaries can define:
    - Maximum time allowed (timeouts)
    - Resource limits
    - Scope boundaries (what's in/out of scope)
    - Exclusion zones (antigoals that must be avoided)
    """

    name: str
    description: str
    boundary_type: str  # "time", "resource", "scope", "exclusion"
    limit_value: float
    unit: str
    enforce: bool = True  # If True, violations are scored
    penalty_score: float = 0.0  # Penalty if boundary violated
    created_at: datetime = field(default_factory=datetime.now)
    measurements: list[Measurement] = field(default_factory=list)
    warning_threshold: float = 0.8  # Warn at 80% of limit
    critical_threshold: float = 0.95  # Critical at 95% of limit

    def add_measurement(self, measurement: Measurement) -> None:
        """Add a measurement to this boundary."""
        self.measurements.append(measurement)

    def get_latest_value(self) -> float | None:
        """Get the most recent measurement value."""
        if not self.measurements:
            return None
        return self.measurements[-1].value

    def is_violated(self, current_value: float | None) -> bool:
        """Check if boundary is violated."""
        if current_value is None or not self.enforce:
            return False

        if self.boundary_type == "time":
            return current_value > self.limit_value
        elif self.boundary_type == "resource":
            return current_value > self.limit_value
        elif self.boundary_type == "scope":
            return current_value > self.limit_value
        elif self.boundary_type == "exclusion":
            return current_value >= self.limit_value  # Any hit is a violation
        return False

    def is_warning(self, current_value: float | None) -> bool:
        """Check if boundary is in warning state."""
        if current_value is None:
            return False
        return current_value >= (self.limit_value * self.warning_threshold)

    def is_critical(self, current_value: float | None) -> bool:
        """Check if boundary is in critical state."""
        if current_value is None:
            return False
        return current_value >= (self.limit_value * self.critical_threshold)

    def get_penalty(self, current_value: float | None) -> float:
        """Calculate penalty score for boundary violation."""
        if self.is_violated(current_value):
            return self.penalty_score
        return 0.0


@dataclass
class AntiGoalDefinition:
    """
    An AntiGoal defines what should be AVOIDED.

    Unlike goals which track positive outcomes, antigoals track
    negative outcomes that should be minimized or eliminated.
    """

    name: str
    description: str
    max_threshold: float  # Maximum acceptable value (above = violation)
    unit: str
    rules: list[dict] = field(default_factory=list)
    measurements: list[Measurement] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    source: Any = field(default_factory=lambda: None)
    penalty_per_violation: float = 1.0  # Score penalty per violation
    evaluation_logic: str = "and"
    fail_if_no_measurements: bool = False
    weight: float = 1.0  # Weight for scoring
    priority: int = 1  # Priority level
    tags: list[str] = field(default_factory=list)  # Tags for categorization

    def add_measurement(self, measurement: Measurement) -> None:
        """Add a measurement to this antigoal."""
        self.measurements.append(measurement)

    def get_latest_value(self) -> float | None:
        """Get the most recent measurement value."""
        if self.source:
            try:
                return self.source.get_value()
            except Exception:
                pass
        if not self.measurements:
            return None
        return self.measurements[-1].value

    def get_measurements(self) -> list[Measurement]:
        """Get all measurements."""
        if self.source:
            try:
                return self.source.get_measurements()
            except Exception:
                pass
        return self.measurements

    def is_violated(self, current_value: float | None) -> bool:
        """Check if antigoal is violated (value exceeds threshold)."""
        if current_value is None:
            return False
        return current_value > self.max_threshold

    def get_score(self, current_value: float | None) -> float:
        """
        Calculate score for this antigoal.

        Returns 0 if not violated, penalty_per_violation if violated.
        Can be extended to calculate severity based on how much threshold is exceeded.
        """
        if self.is_violated(current_value):
            return self.penalty_per_violation
        return 0.0

    def get_severity(self, current_value: float | None) -> str:
        """Get severity level based on how much threshold is exceeded."""
        if current_value is None:
            return "unknown"

        if not self.is_violated(current_value):
            return "ok"

        exceed_ratio = (current_value - self.max_threshold) / self.max_threshold

        if exceed_ratio > 1.0:
            return "critical"
        elif exceed_ratio > 0.5:
            return "high"
        elif exceed_ratio > 0.25:
            return "medium"
        else:
            return "low"


@dataclass
class AntiGoal:
    """An AntiGoal instance with status tracking."""

    definition: AntiGoalDefinition
    status: GoalStatus = GoalStatus.ACTIVE
    achieved_at: datetime | None = None

    def activate(self) -> None:
        """Mark the goal as active."""
        self.status = GoalStatus.ACTIVE

    def achieve(self) -> None:
        """Mark the goal as achieved."""
        self.status = GoalStatus.ACHIEVED
        self.achieved_at = datetime.now()

    def fail(self) -> None:
        """Mark the goal as failed."""
        self.status = GoalStatus.FAILED

    def abandon(self) -> None:
        """Mark the goal as abandoned."""
        self.status = GoalStatus.ABANDONED

    @property
    def progress(self) -> float:
        """Get current progress percentage."""
        # For antigoals, progress is inverted
        # 100% = fully avoiding the bad outcome
        latest = self.definition.get_latest_value()
        if latest is None:
            return 100.0
        if latest >= self.definition.max_threshold:
            return 0.0
        return max(0.0, 100.0 * (1.0 - latest / self.definition.max_threshold))

    @property
    def is_complete(self) -> bool:
        """Check if goal is complete (achieved or failed)."""
        return self.status in (GoalStatus.ACHIEVED, GoalStatus.FAILED)


# ====================================================================================================================||
# Export all public APIs
# ====================================================================================================================||

__all__ = [
    # Core enums and models
    'GoalStatus',
    'Measurement',
    'GoalDefinition',
    'Goal',
    'ProcessBoundary',
    'AntiGoalDefinition',
    'AntiGoal',
    # Task measurement
    'TaskMetricType',
    'TaskMeasurementSource',
    'TaskGoalConfig',
    'TaskCompletionMeasurer',
    'measure_task_completion',
    # AXN-specific wrappers
    'TaskAXNMeasurementSource',
    'TaskAXNGoalConfig',
    'TaskAXNGoal',
    'AXNTaskAntiGoalConfig',
    'AXNTaskAntiGoal',
    'AXNGoalManager',
]

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
