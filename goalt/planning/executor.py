# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
    docid:
    name:
    description: >
        Plan executor for GoaLT planning.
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
from typing import Any, Callable
from enum import Enum

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.planning.planner import Plan, PlanStep, PlanStatus
from goalt.planning.state import WorldState

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", ".yaml")


class ExecutionStatus(Enum):
    """Status of plan execution."""

    NOT_STARTED = "not_started"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ExecutionResult:
    """Result of executing a plan."""

    success: bool
    final_state: WorldState
    completed_steps: list[PlanStep] = field(default_factory=list)
    failed_step: PlanStep | None = None
    error_message: str | None = None
    execution_time: float = 0.0

    def __repr__(self) -> str:
        status = "SUCCESS" if self.success else "FAILED"
        return f"ExecutionResult({status}, {len(self.completed_steps)} steps)"


class Executor:
    """
    Executes plans and tracks execution state.
    Supports step-by-step execution with callbacks.
    """

    def __init__(self, plan: Plan):
        self.plan = plan
        self.current_state: WorldState | None = None
        self.execution_status = ExecutionStatus.NOT_STARTED
        self.completed_steps: list[PlanStep] = []
        self._step_callbacks: dict[str, Callable] = {}
        self._start_time: float = 0.0

    def set_callback(self, action_name: str, callback: Callable) -> None:
        """Set a callback to execute when a specific action runs."""
        self._step_callbacks[action_name] = callback

    def pre_execute(self, state: WorldState) -> None:
        """Hook called before plan execution starts."""
        self.current_state = state.copy()
        self.plan.initial_state = state.copy()
        self.execution_status = ExecutionStatus.NOT_STARTED

    def execute(
        self,
        initial_state: WorldState,
        stop_on_failure: bool = True,
        **execution_kwargs,
    ) -> ExecutionResult:
        """
        Execute the full plan.

        Args:
            initial_state: Starting world state
            stop_on_failure: Stop if a step fails

        Returns:
            ExecutionResult with success/failure info
        """
        import time

        self._start_time = time.time()

        self.pre_execute(initial_state)
        self.execution_status = ExecutionStatus.RUNNING

        for step in self.plan.steps:
            step.status = PlanStatus.IN_PROGRESS

            # Check preconditions
            if not step.action.applicable(self.current_state.predicates):
                step.status = PlanStatus.FAILED
                step.error = "Preconditions not met"

                if stop_on_failure:
                    self.execution_status = ExecutionStatus.FAILED
                    return ExecutionResult(
                        success=False,
                        final_state=self.current_state,
                        completed_steps=self.completed_steps,
                        failed_step=step,
                        error_message=f"Step {step.index} failed: preconditions not met",
                        execution_time=time.time() - self._start_time,
                    )
                continue

            # Execute action callback if present
            if step.action.callback:
                try:
                    result = step.action.callback(
                        self.current_state, step.parameters, **execution_kwargs
                    )
                    step.result = result
                except Exception as e:
                    step.status = PlanStatus.FAILED
                    step.error = str(e)

                    if stop_on_failure:
                        self.execution_status = ExecutionStatus.FAILED
                        return ExecutionResult(
                            success=False,
                            final_state=self.current_state,
                            completed_steps=self.completed_steps,
                            failed_step=step,
                            error_message=f"Step {step.index} error: {e}",
                            execution_time=time.time() - self._start_time,
                        )
                        continue
            else:
                # No callback, just apply effects
                new_predicates = step.action.apply(self.current_state.predicates)
                self.current_state.predicates = new_predicates

            # Run registered callback
            if step.action.name in self._step_callbacks:
                self._step_callbacks[step.action.name](
                    self.current_state, step.parameters
                )

            step.status = PlanStatus.COMPLETED
            self.completed_steps.append(step)

        # Check if goal was achieved
        if self.plan.goal_state:
            success = self.current_state.satisfies(self.plan.goal_state)
        else:
            success = True

        self.execution_status = (
            ExecutionStatus.COMPLETED if success else ExecutionStatus.FAILED
        )

        return ExecutionResult(
            success=success,
            final_state=self.current_state,
            completed_steps=self.completed_steps,
            execution_time=time.time() - self._start_time,
        )

    def execute_step(self, state: WorldState) -> tuple[WorldState, PlanStep | None]:
        """
        Execute a single step.
        Returns (new_state, completed_step) or (state, None) if no more steps.
        """
        if self.execution_status == ExecutionStatus.NOT_STARTED:
            self.pre_execute(state)
            self.execution_status = ExecutionStatus.RUNNING

        # Find next incomplete step
        next_step = None
        for step in self.plan.steps:
            if step.status == PlanStatus.PENDING:
                next_step = step
                break

        if next_step is None:
            return state, None

        # Execute the step
        next_step.status = PlanStatus.IN_PROGRESS

        if next_step.action.applicable(state.predicates):
            new_state = next_step.action.apply(state.predicates)
            next_step.status = PlanStatus.COMPLETED
            self.completed_steps.append(next_step)
            return new_state, next_step

        next_step.status = PlanStatus.FAILED
        next_step.error = "Preconditions not met"
        return state, next_step

    def reset(self) -> None:
        """Reset execution state for replay."""
        for step in self.plan.steps:
            step.status = PlanStatus.PENDING
            step.result = None
            step.error = None
        self.completed_steps.clear()
        self.execution_status = ExecutionStatus.NOT_STARTED
        self.current_state = None

    def get_progress(self) -> float:
        """Get execution progress as percentage."""
        if not self.plan.steps:
            return 100.0
        completed = sum(1 for s in self.plan.steps if s.status == PlanStatus.COMPLETED)
        return (completed / len(self.plan.steps)) * 100


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
