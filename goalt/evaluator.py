"""
Goal Evaluation and Reporting for GoaLT.

Evaluates goal progress against rules and generates detailed reports.
"""

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Any

from goalt.goalt import Goal, GoalDefinition, GoalStatus, Measurement


class EvaluationResult(Enum):
    """Result of goal evaluation."""

    PASSED = "passed"
    FAILED = "failed"
    PENDING = "pending"
    INCONCLUSIVE = "inconclusive"


@dataclass
class RuleResult:
    """Result of evaluating a single rule."""

    rule: dict
    passed: bool
    message: str
    evaluated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "rule": self.rule,
            "passed": self.passed,
            "message": self.message,
            "evaluated_at": self.evaluated_at.isoformat(),
        }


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
class GoalReport:
    """Complete report for one or more goals."""

    goals: list[GoalEvaluation]
    summary: dict
    generated_at: datetime = field(default_factory=datetime.now)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "goals": [g.to_dict() for g in self.goals],
            "summary": self.summary,
            "generated_at": self.generated_at.isoformat(),
            "metadata": self.metadata,
        }

    def to_json(self, indent: int = 2) -> str:
        """Export report as JSON string."""
        return json.dumps(self.to_dict(), indent=indent)

    def to_markdown(self) -> str:
        """Export report as Markdown string."""
        lines = [
            "# Goal Attainment Report",
            "",
            f"**Generated:** {self.generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## Summary",
            "",
            f"- **Total Goals:** {self.summary.get('total_goals', 0)}",
            f"- **Passed:** {self.summary.get('passed', 0)}",
            f"- **Failed:** {self.summary.get('failed', 0)}",
            f"- **Pending:** {self.summary.get('pending', 0)}",
            f"- **Success Rate:** {self.summary.get('success_rate', 0):.1f}%",
            "",
            "---",
            "",
        ]

        for i, goal_eval in enumerate(self.goals, 1):
            status_icon = (
                "✅"
                if goal_eval.overall_result == EvaluationResult.PASSED
                else (
                    "❌"
                    if goal_eval.overall_result == EvaluationResult.FAILED
                    else "⏳"
                )
            )

            lines.extend(
                [
                    f"## {i}. {goal_eval.goal_name} {status_icon}",
                    "",
                    f"**Status:** {goal_eval.goal_status.value}",
                    f"**Progress:** {goal_eval.progress_percent:.1f}% ({goal_eval.current_value} / {goal_eval.target_value} {goal_eval.unit})",
                    f"**Result:** {goal_eval.overall_result.value.upper()}",
                    "",
                    "### Rules Evaluation",
                    "",
                ]
            )

            for rule in goal_eval.rule_results:
                icon = "✅" if rule.passed else "❌"
                lines.append(f"- {icon} {rule.message}")

            lines.append("")

        return "\n".join(lines)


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


def generate_report(goals: list[Goal], **kwargs) -> GoalReport:
    """
    Generate a complete report for multiple goals.

    Args:
        goals: List of Goal objects to evaluate.
        **kwargs: Additional settings for GoalEvaluator.

    Returns:
        GoalReport with all evaluations.
    """
    evaluator = GoalEvaluator(**kwargs)
    evaluations = []

    for goal in goals:
        evaluation = evaluator.evaluate(goal)
        evaluations.append(evaluation)

    # Generate summary
    passed = sum(1 for e in evaluations if e.overall_result == EvaluationResult.PASSED)
    failed = sum(1 for e in evaluations if e.overall_result == EvaluationResult.FAILED)
    pending = sum(
        1 for e in evaluations if e.overall_result == EvaluationResult.PENDING
    )
    total = len(evaluations)

    summary = {
        "total_goals": total,
        "passed": passed,
        "failed": failed,
        "pending": pending,
        "success_rate": (passed / total * 100) if total > 0 else 0,
    }

    return GoalReport(goals=evaluations, summary=summary)


__all__ = [
    "EvaluationResult",
    "RuleResult",
    "GoalEvaluation",
    "GoalReport",
    "GoalEvaluator",
    "generate_report",
]
