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
