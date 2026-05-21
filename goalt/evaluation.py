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
from goalt.utilities.schema import GoalEvaluation, EvaluationResult, Goal, RuleResult, TaskMetricType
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
                    result = step.action.callback(self.current_state, step.parameters, **execution_kwargs)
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
                self._step_callbacks[step.action.name](self.current_state, step.parameters)

            step.status = PlanStatus.COMPLETED
            self.completed_steps.append(step)

        # Check if goal was achieved
        if self.plan.goal_state:
            success = self.current_state.satisfies(self.plan.goal_state)
        else:
            success = True

        self.execution_status = ExecutionStatus.COMPLETED if success else ExecutionStatus.FAILED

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

    # def evaluate(self) -> GoalEvaluation:
    #     """Evaluate the goal."""
    #     evaluator = GoalEvaluator()
    #
    #     # If task is completed, mark goal as achieved first
    #     if hasattr(self.task, "status"):
    #         if self.task.status == TaskAXNStatus.COMPLETED:
    #             self.goal.status = GoalStatus.ACHIEVED
    #         elif self.task.status == TaskAXNStatus.FAILED:
    #             self.goal.status = GoalStatus.FAILED
    #         elif self.task.status == TaskAXNStatus.RUNNING:
    #             self.goal.status = GoalStatus.ACTIVE
    #
    #     return evaluator.evaluate(self.goal)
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
        pass_if_no = getattr(definition, "pass_if_no_measurements", None) or self.pass_if_no_measurements

        # Evaluate rules
        rule_results = self._evaluate_rules(rules, current_value, progress, definition.target_value)

        # Determine overall result
        if not definition.measurements and pass_if_no:
            overall = EvaluationResult.PASSED
        elif not rule_results:
            overall = EvaluationResult.PENDING
        elif logic == "or":
            overall = EvaluationResult.PASSED if any(r.passed for r in rule_results) else EvaluationResult.FAILED
        else:  # and
            overall = EvaluationResult.PASSED if all(r.passed for r in rule_results) else EvaluationResult.FAILED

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

    def get_report(self) -> dict:
        """Get goal report."""
        evaluator = GoalEvaluator()
        evaluation = evaluator.evaluate(self.goal)

        # Handle messages attribute (may not exist in all versions)
        messages = []
        if hasattr(evaluation, "messages"):
            messages = [str(m) for m in evaluation.messages]
        elif hasattr(evaluation, "details"):
            messages = [str(d) for d in evaluation.details] if evaluation.details else []

        return {
            "goal_name": self.definition.name,
            "overall_result": evaluation.overall_result.value,
            "current_value": evaluation.current_value,
            "progress_percent": evaluation.progress_percent,
            "messages": messages,
        }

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
                result = RuleResult(rule=rule, passed=False, message=f"Unknown rule type: {rule_type}")

            results.append(result)

        return results

    def _evaluate_threshold(self, rule: dict, current_value: float | None, progress: float) -> RuleResult:
        """Evaluate a threshold rule."""
        condition = rule.get("condition", "gte")
        value = rule.get("value", 0)
        message = rule.get("message", f"Must satisfy threshold: {condition} {value}")

        if current_value is None:
            return RuleResult(rule=rule, passed=False, message="No measurements available")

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
            return RuleResult(rule=rule, passed=False, message="No measurements available")

        passed = current_value >= value
        return RuleResult(rule=rule, passed=passed, message=message)

    def _evaluate_maximum(self, rule: dict, current_value: float | None) -> RuleResult:
        """Evaluate a maximum value rule."""
        value = rule.get("value", float("inf"))
        message = rule.get("message", f"Maximum value: {value}")

        if current_value is None:
            return RuleResult(rule=rule, passed=False, message="No measurements available")

        passed = current_value <= value
        return RuleResult(rule=rule, passed=passed, message=message)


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


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
