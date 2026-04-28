# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
        docid:
        name:
        description: >
            Planner and plan structures for GoaLT.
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
from enum import Enum

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.planning.domain import Action, Domain, Task
from goalt.planning.state import WorldState

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", ".yaml")


class PlanStatus(Enum):
    """Status of a plan."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    INVALID = "invalid"


@dataclass
class PlanStep:
    """A single step in a plan."""

    action: Action
    parameters: dict[str, Any] = field(default_factory=dict)
    index: int = 0
    status: PlanStatus = PlanStatus.PENDING
    result: Any = None
    error: str | None = None

    def __repr__(self) -> str:
        return f"Step({self.index}: {self.action.name})"


@dataclass
class Plan:
    """
    A sequence of steps to achieve a goal.
    """

    steps: list[PlanStep] = field(default_factory=list)
    domain: Domain | None = None
    initial_state: WorldState | None = None
    goal_state: WorldState | None = None
    status: PlanStatus = PlanStatus.PENDING
    total_cost: float = 0.0

    def __repr__(self) -> str:
        return f"Plan({len(self.steps)} steps, status={self.status.value})"

    def add_step(
        self, action: Action, params: dict[str, Any] | None = None
    ) -> PlanStep:
        """Add a step to the plan."""
        step = PlanStep(action=action, parameters=params or {}, index=len(self.steps))
        self.steps.append(step)
        self.total_cost += action.cost
        return step

    def get_step(self, index: int) -> PlanStep | None:
        """Get a step by index."""
        if 0 <= index < len(self.steps):
            return self.steps[index]
        return None

    def is_complete(self) -> bool:
        """Check if all steps are completed."""
        return all(s.status == PlanStatus.COMPLETED for s in self.steps)

    def is_valid(self, state: WorldState) -> bool:
        """Validate the plan against a state (check preconditions)."""
        current = state.copy()
        for step in self.steps:
            if not step.action.applicable(current.predicates):
                return False
            current = step.action.apply(current.predicates)
        return True

    def simulate(self, state: WorldState) -> WorldState:
        """Simulate executing the plan, returning final state."""
        current = state.copy()
        for step in self.steps:
            if step.action.applicable(current.predicates):
                current = step.action.apply(current.predicates)
        return current


class Planner:
    """
    Base planner class.
    Supports HTN, PDDL-style, and GOAP models approaches.
    """

    def __init__(self, domain: Domain):
        self.domain = domain

    def plan(
        self, initial_state: WorldState, goal: WorldState | Task, **kwargs
    ) -> Plan | None:
        """
        Create a plan from initial state to goal.
        Returns None if no plan found.
        """
        raise NotImplementedError("Subclasses must implement plan()")

    def validate_plan(self, plan: Plan, goal: WorldState) -> bool:
        """Validate that a plan achieves the goal."""
        if not plan.initial_state or not plan.is_complete():
            return False

        # Simulate the plan
        final = plan.simulate(plan.initial_state)
        return final.satisfies(goal)

    def estimate_cost(self, plan: Plan) -> float:
        """Estimate the total cost of a plan."""
        return sum(step.action.cost for step in plan.steps)

    def heuristic(self, state: WorldState, goal: WorldState) -> float:
        """
        Default heuristic: count unsatisfied goals.
        Subclasses can override with smarter heuristics.
        """
        count = 0
        for pred, params in goal.predicates.items():
            if not state.has(pred, params):
                count += 1
        return float(count)


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
