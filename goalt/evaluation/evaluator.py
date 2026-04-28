# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
    docid:
    name:
    description: >
        Goal Evaluation and Reporting for GoaLT.
        Evaluates goal progress against rules and generates detailed reports.
    version: 0.0.0.0.0.0
    authority: filesystem
    security: seclvl2
    <(WT)>: -32
"""

# -*- coding: utf-8 -*
# ======================================Standard Library Modules======================================================||
from os.path import dirname, join
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma

from goalt.goals.goals import Goal, GoalDefinition, GoalStatus, Measurement

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "../_data_", ".yaml")


class EvaluationResult(Enum):
    """Result of goal evaluation."""

    PASSED = "passed"
    FAILED = "failed"
    PENDING = "pending"
    INCONCLUSIVE = "inconclusive"


@dataclass
class RuleResult:
    """Result of evaluating a single rule."""

    rule: dict
    passed: bool
    message: str
    evaluated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "rule": self.rule,
            "passed": self.passed,
            "message": self.message,
            "evaluated_at": self.evaluated_at.isoformat(),
        }


@dataclass
class GoalEvaluation:
    """Complete evaluation of a goal."""

    goal_name: str
    goal_status: GoalStatus
    current_value: float | None
    target_value: float
    unit: str
    progress_percent: float
    rule_results: list[RuleResult]
    overall_result: EvaluationResult
    logic: str  # "and" or "or"
    pass_if_no_measurements: bool
    evaluated_at: datetime = field(default_factory=datetime.now)

    @property
    def passed_rules_count(self) -> int:
        return sum(1 for r in self.rule_results if r.passed)

    @property
    def total_rules_count(self) -> int:
        return len(self.rule_results)

    def to_dict(self) -> dict:
        return {
            "goal_name": self.goal_name,
            "goal_status": self.goal_status.value,
            "current_value": self.current_value,
            "target_value": self.target_value,
            "unit": self.unit,
            "progress_percent": round(self.progress_percent, 2),
            "rules": [r.to_dict() for r in self.rule_results],
            "overall_result": self.overall_result.value,
            "logic": self.logic,
            "pass_if_no_measurements": self.pass_if_no_measurements,
            "passed_rules": f"{self.passed_rules_count}/{self.total_rules_count}",
            "evaluated_at": self.evaluated_at.isoformat(),
        }


class GoalEvaluator:
    """Evaluates goals against their rules."""

    def __init__(self, logic: str = "and", pass_if_no_measurements: bool = False):
        """
        Initialize evaluator.

        Args:
            logic: How to combine rule results ("and" or "or")
            pass_if_no_measurements: Consider goal passed if no measurements exist
        """
        self.logic = logic
        self.pass_if_no_measurements = pass_if_no_measurements

    def evaluate(self, goal: Goal) -> GoalEvaluation:
        """
        Evaluate a single goal.

        Args:
            goal: The Goal to evaluate.

        Returns:
            GoalEvaluation with detailed results.
        """
        definition = goal.definition
        current_value = definition.get_latest_value()
        progress = definition.get_progress()

        # Get evaluation settings from definition
        rules = definition.rules
        logic = getattr(definition, "evaluation_logic", None) or self.logic
        pass_if_no = (
            getattr(definition, "pass_if_no_measurements", None)
            or self.pass_if_no_measurements
        )

        # Evaluate rules
        rule_results = self._evaluate_rules(
            rules, current_value, progress, definition.target_value
        )

        # Determine overall result
        if not definition.measurements and pass_if_no:
            overall = EvaluationResult.PASSED
        elif not rule_results:
            overall = EvaluationResult.PENDING
        elif logic == "or":
            overall = (
                EvaluationResult.PASSED
                if any(r.passed for r in rule_results)
                else EvaluationResult.FAILED
            )
        else:  # and
            overall = (
                EvaluationResult.PASSED
                if all(r.passed for r in rule_results)
                else EvaluationResult.FAILED
            )

        return GoalEvaluation(
            goal_name=definition.name,
            goal_status=goal.status,
            current_value=current_value,
            target_value=definition.target_value,
            unit=definition.unit,
            progress_percent=progress,
            rule_results=rule_results,
            overall_result=overall,
            logic=logic,
            pass_if_no_measurements=pass_if_no,
        )

    def _evaluate_rules(
        self,
        rules: list[dict],
        current_value: float | None,
        progress: float,
        target_value: float,
    ) -> list[RuleResult]:
        """Evaluate all rules for a goal."""
        results = []

        for rule in rules:
            rule_type = rule.get("type", "threshold")

            if rule_type == "threshold":
                result = self._evaluate_threshold(rule, current_value, progress)
            elif rule_type == "deadline":
                result = self._evaluate_deadline(rule)
            elif rule_type == "minimum":
                result = self._evaluate_minimum(rule, current_value)
            elif rule_type == "maximum":
                result = self._evaluate_maximum(rule, current_value)
            else:
                result = RuleResult(
                    rule=rule, passed=False, message=f"Unknown rule type: {rule_type}"
                )

            results.append(result)

        return results

    def _evaluate_threshold(
        self, rule: dict, current_value: float | None, progress: float
    ) -> RuleResult:
        """Evaluate a threshold rule."""
        condition = rule.get("condition", "gte")
        value = rule.get("value", 0)
        message = rule.get("message", f"Must satisfy threshold: {condition} {value}")

        if current_value is None:
            return RuleResult(
                rule=rule, passed=False, message="No measurements available"
            )

        if condition == "gte":
            passed = current_value >= value
        elif condition == "lte":
            passed = current_value <= value
        elif condition == "gt":
            passed = current_value > value
        elif condition == "lt":
            passed = current_value < value
        elif condition == "eq":
            passed = current_value == value
        else:
            passed = False
            message = f"Unknown condition: {condition}"

        return RuleResult(rule=rule, passed=passed, message=message)

    def _evaluate_deadline(self, rule: dict) -> RuleResult:
        """Evaluate a deadline rule."""
        deadline_str = rule.get("date")
        message = rule.get("message", f"Deadline: {deadline_str}")

        if not deadline_str:
            return RuleResult(rule=rule, passed=False, message="No deadline specified")

        try:
            deadline = datetime.fromisoformat(deadline_str)
            now = datetime.now()
            passed = now <= deadline
            if not passed:
                message = f"Deadline passed: {deadline_str}"
        except ValueError:
            passed = False
            message = f"Invalid deadline format: {deadline_str}"

        return RuleResult(rule=rule, passed=passed, message=message)

    def _evaluate_minimum(self, rule: dict, current_value: float | None) -> RuleResult:
        """Evaluate a minimum value rule."""
        value = rule.get("value", 0)
        message = rule.get("message", f"Minimum value: {value}")

        if current_value is None:
            return RuleResult(
                rule=rule, passed=False, message="No measurements available"
            )

        passed = current_value >= value
        return RuleResult(rule=rule, passed=passed, message=message)

    def _evaluate_maximum(self, rule: dict, current_value: float | None) -> RuleResult:
        """Evaluate a maximum value rule."""
        value = rule.get("value", float("inf"))
        message = rule.get("message", f"Maximum value: {value}")

        if current_value is None:
            return RuleResult(
                rule=rule, passed=False, message="No measurements available"
            )

        passed = current_value <= value
        return RuleResult(rule=rule, passed=passed, message=message)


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
class Measurement:
    """A measurement value for tracking goal progress."""

    name: str
    value: float
    unit: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: dict = field(default_factory=dict)

    def __repr__(self) -> str:
        return f"Measurement({self.name}={self.value} {self.unit})"


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
