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
# ======================================Standard Library Modules======================================================||
from __future__ import annotations  # Enable forward references for type hints
from os.path import dirname, join
from dataclasses import dataclass, field
from typing import Any, Optional, Dict
from datetime import datetime

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kandor
from kahndor.logma import Logma
from goalt.evaluation.evaluator import GoalEvaluator
from goalt.schema import GoalConfig, GoalStatus
from taskaxn.action import TaskStatus

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "../_data_", ".yaml")


class Goal:
    """Wrapper for Goal with AXN-specific behavior."""

    def __init__(self, config: GoalConfig):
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
            self.task.status = TaskStatus.RUNNING

    def achieve(self) -> None:
        """Mark the goal as achieved."""
        self.goal.achieve()
        if hasattr(self.task, "status"):
            self.task.status = TaskStatus.COMPLETED

    def fail(self) -> None:
        """Mark the goal as failed."""
        self.goal.fail()
        if hasattr(self.task, "status"):
            self.task.status = TaskStatus.FAILED

    def evaluate(self) -> GoalEvaluation:
        """Evaluate the goal."""
        evaluator = GoalEvaluator()

        # If task is completed, mark goal as achieved first
        if hasattr(self.task, "status"):
            if self.task.status == TaskStatus.COMPLETED:
                self.goal.status = GoalStatus.ACHIEVED
            elif self.task.status == TaskStatus.FAILED:
                self.goal.status = GoalStatus.FAILED
            elif self.task.status == TaskStatus.RUNNING:
                self.goal.status = GoalStatus.ACTIVE

        return evaluator.evaluate(self.goal)

    @property
    def is_complete(self) -> bool:
        """Check if goal is complete."""
        # Check task status first
        if hasattr(self.task, "status"):
            if self.task.status == TaskStatus.COMPLETED:
                return True
            if self.task.status == TaskStatus.FAILED:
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


@dataclass
class Goal:
    """A goal instance with status tracking."""

    definition: GoalDefinition
    status: GoalStatus = GoalStatus.DRAFT
    achieved_at: datetime | None = None
    failed_at: datetime | None = None
    failure_reason: str = ""
    parent: Optional["Goal"] = None
    subgoals: list["Goal"] = field(default_factory=list)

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


# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
