# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
        docid:
        name:
        description: >
            World state representation for models.
        version: 0.0.0.0.0.0
        authority: filesystem
        security: seclvl2
        <(WT)>: -32
"""

# -*- coding: utf-8 -*
# ======================================Standard Library Modules======================================================||
from os.path import abspath, dirname, join
import datetime as dt
from dataclasses import dataclass, field
from typing import Any

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", ".yaml")


@dataclass
class StateDelta:
    """A change in world state (for tracking what changed)."""

    predicate: str
    old_value: Any = None
    new_value: Any = None

    def __repr__(self) -> str:
        if self.old_value is None:
            return f"+{self.predicate}={self.new_value}"
        elif self.new_value is None:
            return f"-{self.predicate}={self.old_value}"
        else:
            return f"{self.predicate}: {self.old_value} -> {self.new_value}"


@dataclass
class WorldState:
    """
    Represents the current world state for models.
    Uses a flat predicate-based structure similar to STRIPS/PDDL.

    State format: {predicate_name: {param_name: value}}
    Example: {"at": {"obj": "robot", "loc": "room1"}, "holding": {}}
    """

    predicates: dict[str, dict[str, Any]] = field(default_factory=dict)
    fluents: dict[str, float] = field(default_factory=dict)  # Numeric fluents

    def __repr__(self) -> str:
        pred_str = ", ".join(f"{k}({v})" for k, v in self.predicates.items())
        fluent_str = ", ".join(f"{k}={v}" for k, v in self.fluents.items())
        return f"WorldState([{pred_str}] [{fluent_str}])"

    def copy(self) -> "WorldState":
        """Create a deep copy of this state."""
        return WorldState(
            predicates={k: v.copy() for k, v in self.predicates.items()},
            fluents=self.fluents.copy(),
        )

    def get(self, predicate: str, default: Any = None) -> Any:
        """Get a predicate value."""
        return self.predicates.get(predicate, default)

    def set(self, predicate: str, params: dict[str, Any] | None = None) -> None:
        """Set a predicate to true (with optional params)."""
        if params is None:
            params = {}
        self.predicates[predicate] = params

    def unset(self, predicate: str) -> None:
        """Remove a predicate."""
        self.predicates.pop(predicate, None)

    def has(self, predicate: str, params: dict[str, Any] | None = None) -> bool:
        """Check if a predicate holds in this state."""
        if predicate not in self.predicates:
            return False
        if params is None:
            return True
        return self.predicates[predicate] == params

    def set_fluent(self, name: str, value: float) -> None:
        """Set a numeric fluent value."""
        self.fluents[name] = value

    def get_fluent(self, name: str, default: float = 0.0) -> float:
        """Get a numeric fluent value."""
        return self.fluents.get(name, default)

    def apply_delta(self, delta: StateDelta) -> None:
        """Apply a state delta to this state."""
        if delta.new_value is None:
            self.unset(delta.predicate)
        else:
            self.set(
                delta.predicate,
                delta.new_value if isinstance(delta.new_value, dict) else {},
            )

    def satisfies(self, goal: "WorldState") -> bool:
        """Check if this state satisfies a goal state."""
        for pred, params in goal.predicates.items():
            if not self.has(pred, params):
                return False

        # Check fluents (simple >= for now)
        for name, value in goal.fluents.items():
            if self.get_fluent(name) < value:
                return False

        return True

    def diff(self, other: "WorldState") -> list[StateDelta]:
        """Compute differences between this state and another."""
        deltas = []

        for pred, params in other.predicates.items():
            if pred not in self.predicates:
                deltas.append(StateDelta(pred, None, params))
            elif self.predicates[pred] != params:
                deltas.append(StateDelta(pred, self.predicates[pred], params))

        for pred in self.predicates:
            if pred not in other.predicates:
                deltas.append(StateDelta(pred, self.predicates[pred], None))

        for name, value in other.fluents.items():
            if self.fluents.get(name, 0) != value:
                deltas.append(StateDelta(name, self.fluents.get(name), value))

        return deltas


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
