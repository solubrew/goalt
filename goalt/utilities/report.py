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
from dataclasses import dataclass, field
from datetime import datetime
import json

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.evaluation.evaluator import GoalEvaluator, EvaluationResult, GoalEvaluation

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "../_data_", ".yaml")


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


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
