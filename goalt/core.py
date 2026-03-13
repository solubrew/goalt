"""
Core goal definitions and structures for GoaLT.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from enum import Enum


class GoalStatus(Enum):
    """Status of a goal."""
    DRAFT = "draft"
    ACTIVE = "active"
    ACHIEVED = "achieved"
    FAILED = "failed"
    ABANDONED = "abandoned"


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
    
    def add_measurement(self, measurement: Measurement) -> None:
        """Add a measurement to this goal definition."""
        self.measurements.append(measurement)
    
    def get_latest_value(self) -> float | None:
        """Get the most recent measurement value."""
        if not self.measurements:
            return None
        return self.measurements[-1].value
    
    def get_progress(self) -> float:
        """Calculate progress as a percentage (0-100)."""
        latest = self.get_latest_value()
        if latest is None or self.target_value == 0:
            return 0.0
        return min(100.0, (latest / self.target_value) * 100)


@dataclass
class Goal:
    """A goal instance with status tracking."""
    definition: GoalDefinition
    status: GoalStatus = GoalStatus.DRAFT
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
        return self.definition.get_progress()
    
    @property
    def is_complete(self) -> bool:
        """Check if goal is complete (achieved or failed)."""
        return self.status in (GoalStatus.ACHIEVED, GoalStatus.FAILED)
