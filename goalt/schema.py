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
from typing import Any

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.goals.goals import Goal, GoalDefinition, GoalStatus, Measurement
from goalt.sources import AXNSource, create_axn_source

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", ".yaml")


class GoalStatus(Enum):
    """Status of a goal."""

    DRAFT = "draft"
    ACTIVE = "active"
    ACHIEVED = "achieved"
    FAILED = "failed"
    ABANDONED = "abandoned"


class TaskStatus(Enum):
    """Status of a task."""

    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"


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
    task: Any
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


class GoalLoadError(Exception):
    """Error loading a goal from YAML."""

    pass


# Registry of measurement source factories
MEASUREMENT_SOURCES = {
    "axn": create_axn_source,
}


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
    evaluation = data.get("evaluation", {})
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
