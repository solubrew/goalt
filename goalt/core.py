"""
Core goal definitions and structures for GoaLT.
"""

from __future__ import annotations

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
