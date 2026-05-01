"""Interactive rubrics scorer."""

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
from os.path import abspath, dirname, join
import datetime as dt
from typing import Optional

# ======================================3rd Party Library Modules=====================================================||
import typer

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.rubrics.models import (
    Rubric,
    RubricScore,
    CategoryScore,
    SubCategoryScore,
    CriterionScore,
)

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", ".yaml")


class InteractiveScorer:
    """Interactive scorer for rubrics."""

    def __init__(self, rubric: Rubric):
        self.rubric = rubric
        self.criterion_scores: list[CriterionScore] = []

    def run(self) -> RubricScore:
        """Run the interactive scoring session."""
        typer.echo(f"\nScoring with rubrics: {self.rubric.name}")
        typer.echo("-" * 50)

        category_scores = []

        for category in self.rubric.categories:
            typer.echo(f"\n[{category.name}] (weight: {category.weight * 100}%)")
            subcategory_scores = []

            for subcategory in category.subcategories:
                typer.echo(f"\n  {subcategory.name}")
                sub_criterion_scores = []

                for criterion in subcategory.criteria:
                    score = self._prompt_criterion(criterion, subcategory)
                    sub_criterion_scores.append(score)
                    self.criterion_scores.append(score)

                subcategory_score = SubCategoryScore(
                    subcategory=subcategory,
                    criterion_scores=sub_criterion_scores,
                )
                subcategory_scores.append(subcategory_score)

                typer.echo(
                    f"  Subtotal: {subcategory_score.total_points}/{subcategory_score.max_points}"
                )

            category_score = CategoryScore(
                category=category,
                subcategory_scores=subcategory_scores,
            )
            category_scores.append(category_score)

            typer.echo(f"\n{category.name} Score: {category_score.percentage:.1f}%")

        # Get overall notes
        typer.echo("\n" + "-" * 50)
        notes = typer.prompt(
            "Overall notes (optional, press Enter to skip)", default=""
        )

        return RubricScore(
            rubric=self.rubric,
            category_scores=category_scores,
            notes=notes,
        )

    def _prompt_criterion(self, criterion, subcategory) -> CriterionScore:
        """Prompt for a single criterion score."""
        typer.echo(f"\n    {criterion.name}")
        if criterion.description:
            typer.echo(f"    {criterion.description}")
        typer.echo(f"    Max points: {criterion.max_points}")

        while True:
            response = typer.prompt(
                f"    Points (0-{criterion.max_points})",
                default="0",
            )
            try:
                points = float(response)
                if 0 <= points <= criterion.max_points:
                    break
                typer.secho(
                    f"    Please enter a value between 0 and {criterion.max_points}",
                    fg=typer.colors.YELLOW,
                )
            except ValueError:
                typer.secho("    Please enter a number", fg=typer.colors.YELLOW)

        notes = typer.prompt("    Notes (optional)", default="")

        return CriterionScore(
            criterion=criterion,
            points=points,
            notes=notes,
        )


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
