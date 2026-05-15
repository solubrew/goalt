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

# -*- coding: utf-8 -*
# ======================================Standard Library Modules======================================================||
from os.path import dirname, join
from enum import Enum
import yaml
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any, Optional, Dict
from datetime import datetime

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from taskaxn.schema import TaskAXNStatus
from goalt.utilities.metrics import GoalMeasurement, RuleResult

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", "schema.yaml")


class TaskMetricType:
    """Types of metrics for task measurement."""

    ITERATIONS = "iterations"
    TOOLS_USED = "tools_used"
    TIME_SPENT = "time_spent"
    SUBTASKS_COMPLETED = "subtasks_completed"
    SUCCESS_RATE = "success_rate"
    ERROR_COUNT = "error_count"
    QUALITY_SCORE = "quality_score"


class EvaluationResult(Enum):
    """Result of goal evaluation."""

    PASSED = "passed"
    FAILED = "failed"
    PENDING = "pending"
    INCONCLUSIVE = "inconclusive"


class GoalStatus(Enum):
    """Status of a goal."""

    DRAFT = "draft"
    ACTIVE = "active"
    ACHIEVED = "achieved"
    FAILED = "failed"
    ABANDONED = "abandoned"


@dataclass
class AntiGoalConfig:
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


@dataclass
class AntiGoalStatus(Enum):
    """Status of an anti-goal."""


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


@dataclass
class GoalDefinition:
    """Definition of a goal with rules and measurements."""

    name: str
    description: str
    target_value: float
    unit: str
    rules: list[dict] = field(default_factory=list)
    measurements: list[GoalMeasurement] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    source: Any = field(
        default_factory=lambda: None
    )  # GoalMeasurement source (e.g., AXN)
    evaluation_logic: str = "and"  # How to combine rules: "and" or "or"
    pass_if_no_measurements: bool = False  # Pass if no measurements exist
    weight: float = 1.0  # Weight for scoring
    priority: int = 1  # Priority level
    tags: list[str] = field(default_factory=list)  # Tags for categorization

    def add_measurement(self, measurement: GoalMeasurement) -> None:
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

    def get_measurements(self) -> list[GoalMeasurement]:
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
class GoalConfig:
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
    task: Any = None
    goal_name: str = ""
    goal_description: str = ""
    rules: list[dict] = field(default_factory=list)
    evaluation_logic: str = "and"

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

    def __post_init__(self):
        if not self.goal_name:
            self.goal_name = f"goal_{self.task.aid}"
        if not self.goal_description:
            self.goal_description = f"Goal for task {self.task.name}"


class GoalLoadError(Exception):
    """Error loading a goal from YAML."""

    pass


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
    measurements: list[GoalMeasurement] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    source: Any = field(default_factory=lambda: None)
    penalty_per_violation: float = 1.0  # Score penalty per violation
    evaluation_logic: str = "and"
    fail_if_no_measurements: bool = False
    weight: float = 1.0  # Weight for scoring
    priority: int = 1  # Priority level
    tags: list[str] = field(default_factory=list)  # Tags for categorization

    def add_measurement(self, measurement: GoalMeasurement) -> None:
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

    def get_measurements(self) -> list[GoalMeasurement]:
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

    def _post_init_(self, config: AntiGoalConfig):
        """Initialize AntiGoal with config."""
        self.config = config
        self.task = config.task
        # # Create measurement source
        # self.measurement_source = TaskAXNGoalMeasurementSource(self.task)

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

    config = None
    # Create measurement source
    # self.measurement_source = TaskAXNGoalMeasurementSource(self.task)
    # Build rules - only add default rule if no custom rules provided
    goal_rules = []
    if config:
        goal_rules = config.rules
        # Add default completion rule only if no custom rules provided
    if goal_rules == []:
        goal_rules.append(
            {
                "type": "threshold",
                "condition": "gte",
                "value": 1.0,
                "message": "Task must be completed",
            }
        )

    def abandon(self) -> None:
        """Mark the goal as abandoned."""
        self.status = GoalStatus.ABANDONED

    def activate(self) -> None:
        """Activate the goal."""
        self.goal.activate()
        if hasattr(self.task, "status"):
            self.task.status = TaskAXNStatus.RUNNING
        self.status = GoalStatus.ACTIVE

    def achieve(self) -> None:
        """Mark the goal as achieved."""
        self.goal.achieve()
        if hasattr(self.task, "status"):
            self.task.status = TaskAXNStatus.COMPLETED
        self.status = GoalStatus.ACHIEVED
        self.achieved_at = datetime.now()

    def add_progress(self, progress: str):
        """Add progress to the goal."""
        pass

    def fail(self, reason: str = "") -> None:
        """Mark the goal as failed."""
        self.status = GoalStatus.FAILED
        self.failed_at = datetime.now()
        self.failure_reason = reason
        self.goal.fail()
        if hasattr(self.task, "status"):
            self.task.status = TaskAXNStatus.FAILED

    @property
    def is_active(self) -> bool:
        """Check if goal is active."""
        return self.status == GoalStatus.ACTIVE

    @property
    def is_complete(self) -> bool:
        """Check if goal is complete."""
        # Check task status first
        self.status in (GoalStatus.ACHIEVED, GoalStatus.FAILED)
        if hasattr(self.task, "status"):
            if self.task.status == TaskAXNStatus.COMPLETED:
                return True
            if self.task.status == TaskAXNStatus.FAILED:
                return True
        return self.goal.is_complete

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

    def set_definition(self, definition: Dict) -> None:
        """Add a subgoal definition to this goal."""
        # Create GoaLT goal definition
        self.definition = GoalDefinition(
            name=self.config.goal_name,
            description=self.config.goal_description,
            target_value=1.0,  # Completion = 1.0
            unit="ratio",
            rules=definition.get("rules", []),
            source=self.measurement_source,
            evaluation_logic=self.config.evaluation_logic,
            pass_if_no_measurements=False,
        )
        # # Create goal instance
        # self.goal = Goal(definition=self.definition, status=GoalStatus.DRAFT)

    @property
    def progress(self) -> float:
        """Get current progress percentage."""
        self.definition.get_progress()
        return self.goal.progress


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
    measurements: list[GoalMeasurement] = field(default_factory=list)
    warning_threshold: float = 0.8  # Warn at 80% of limit
    critical_threshold: float = 0.95  # Critical at 95% of limit

    def add_measurement(self, measurement: GoalMeasurement) -> None:
        """Add a measurement to this boundary."""
        self.measurements.append(measurement)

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

    def get_latest_value(self) -> float | None:
        """Get the most recent measurement value."""
        if not self.measurements:
            return None
        return self.measurements[-1].value

    def get_penalty(self, current_value: float | None) -> float:
        """Calculate penalty score for boundary violation."""
        if self.is_violated(current_value):
            return self.penalty_score
        return 0.0


def load_goal_from_yaml(file_path: str | Path) -> Goal:
    """
    Load a goal definition from a YAML file.

    Args:
        file_path: Path to the YAML file containing goal definition.

    Returns:
        A Goal object with the parsed definition.

    Raises:
        GoalLoadError: If the YAML is invalid or missing required fields.
    """
    path = Path(file_path)

    if not path.exists():
        raise GoalLoadError(f"Goal file not found: {path}")

    try:
        with open(path, "r") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise GoalLoadError(f"Invalid YAML in {path}: {e}")

    if not data:
        raise GoalLoadError(f"Empty goal file: {path}")

    return _parse_goal_data(data, path.stem)


def _parse_goal_data(data: dict, default_name: str) -> Goal:
    """Parse goal data dictionary into a Goal object."""

    # Required fields
    name = data.get("name", default_name)
    description = data.get("description", "")
    target_value = data.get("target_value")

    if target_value is None:
        raise GoalLoadError(f"Missing required field 'target_value' in goal '{name}'")

    unit = data.get("unit", "items")

    # Optional fields
    rules = data.get("rules", [])
    created_at = data.get("created_at")
    if created_at:
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
    else:
        created_at = datetime.now()

    # Parse evaluation settings
    evaluation = data.get("../evaluation", {})
    evaluation_logic = evaluation.get("logic", "and")
    pass_if_no_measurements = evaluation.get("pass_if_no_measurements", False)

    # Parse source configuration (e.g., AXN)
    source_config = data.get("source")
    source = None
    if source_config:
        source_type = source_config.get("type", "manual").lower()
        if source_type in MEASUREMENT_SOURCES:
            source = MEASUREMENT_SOURCES[source_type](source_config)

    # Build GoalDefinition
    definition = GoalDefinition(
        name=name,
        description=description,
        target_value=float(target_value),
        unit=unit,
        rules=rules,
        created_at=created_at,
        evaluation_logic=evaluation_logic,
        pass_if_no_measurements=pass_if_no_measurements,
    )

    # Add source if configured (for dynamic measurement)
    if source:
        definition.source = source

    # Add measurements if present (manual)
    measurements = data.get("measurements", [])
    for m in measurements:
        measurement = Measurement(
            name=m.get("name", name),
            value=float(m["value"]),
            unit=m.get("unit", unit),
            timestamp=(
                datetime.fromisoformat(m["timestamp"])
                if "timestamp" in m
                else datetime.now()
            ),
            metadata=m.get("metadata", {}),
        )
        definition.add_measurement(measurement)

    # Create Goal with initial status
    initial_status = GoalStatus(data.get("status", "draft").lower())
    goal = Goal(definition=definition, status=initial_status)

    return goal


def load_goals_from_directory(dir_path: str | Path) -> list[Goal]:
    """
    Load all goal YAML files from a directory.

    Args:
        dir_path: Path to directory containing YAML goal files.

    Returns:
        List of Goal objects loaded from the directory.
    """
    path = Path(dir_path)
    goals = []

    for yaml_file in path.glob("*.yaml"):
        try:
            goal = load_goal_from_yaml(yaml_file)
            goals.append(goal)
        except GoalLoadError as e:
            logger.warning(f"Warning: Failed to load {yaml_file}: {e}")

    for yml_file in path.glob("*.yml"):
        try:
            goal = load_goal_from_yaml(yml_file)
            goals.append(goal)
        except GoalLoadError as e:
            logger.warning(f"Warning: Failed to load {yml_file}: {e}")

    return goals


# Default YAML schema for goals
GOAL_SCHEMA = """
# Goal YAML Schema Example

name: "Example Goal Name"
description: "Description of what this goal aims to achieve"
target_value: 100.0
unit: "items"  # or "percent", "dollars", "hours", etc.

status: "draft"  # draft, active, achieved, failed, abandoned

rules:
  - type: "threshold"
    condition: "gte"
    value: 80.0
    message: "Must achieve at least 80% of target"
  - type: "deadline"
    date: "2026-12-31"
    message: "Goal must be achieved by end of year"

# Option 1: Manual measurements (as before)
measurements:
  - name: "example_goal"
    value: 75.0
    unit: "items"
    timestamp: "2026-03-14T10:00:00"
    metadata:
      source: "manual"
      notes: "Initial measurement"

# Option 2: Automated source (e.g., AXN tasks)
source:
  type: "axn"
  metric: "completion_rate"  # completion_rate, completed_count, total_count
  filters:
    stream: "myproject"  # optional: filter by AXN stream
    status: "active"       # optional: filter by task status
    priority: "high"      # optional: filter by priority

created_at: "2026-01-01T00:00:00"

evaluation:
  logic: "and"  # or "or" - how to combine multiple rules
  pass_if_no_measurements: false
"""
# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
