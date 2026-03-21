"""Rubric manager for loading, saving, and evaluating rubrics."""

import logging
from pathlib import Path
from typing import Optional

from goalt.rubric.models import Rubric

logger = logging.getLogger(__name__)

TEMPLATE_DIR = Path(__file__).parent / "templates"


class RubricManager:
    """Manages rubric lifecycle: load, save, list, evaluate."""

    def __init__(self, rubrics_dir: Optional[Path] = None):
        self.rubrics_dir = rubrics_dir or Path.home() / ".goalt" / "rubrics"
        self.rubrics_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, Rubric] = {}

    def load(self, path: Path) -> Rubric:
        """Load rubric from YAML file."""
        logger.info("Loading rubric from %s", path)
        rubric = Rubric.from_yaml(path)
        errors = rubric.validate()
        if errors:
            raise ValueError(f"Invalid rubric: {', '.join(errors)}")
        self._cache[rubric.name] = rubric
        return rubric

    def save(self, rubric: Rubric, path: Optional[Path] = None) -> Path:
        """Save rubric to YAML file."""
        if path is None:
            path = self.rubrics_dir / f"{rubric.name.lower().replace(' ', '_')}.yaml"
        logger.info("Saving rubric '%s' to %s", rubric.name, path)
        rubric.to_yaml(path)
        self._cache[rubric.name] = rubric
        return path

    def list_installed(self) -> list[Rubric]:
        """List all rubrics in the rubrics directory."""
        rubrics = []
        for path in self.rubrics_dir.glob("*.yaml"):
            try:
                rubric = Rubric.from_yaml(path)
                rubrics.append(rubric)
            except Exception as e:
                logger.warning("Failed to load rubric %s: %s", path, e)
        return rubrics

    def list_templates(self) -> list[Rubric]:
        """List bundled rubric templates."""
        rubrics = []
        for path in TEMPLATE_DIR.glob("*.yaml"):
            try:
                rubric = Rubric.from_yaml(path)
                rubrics.append(rubric)
            except Exception as e:
                logger.warning("Failed to load template %s: %s", path, e)
        return rubrics

    def get(self, name: str) -> Optional[Rubric]:
        """Get rubric by name from cache or disk."""
        if name in self._cache:
            return self._cache[name]

        for path in self.rubrics_dir.glob("*.yaml"):
            if path.stem.replace("_", " ") == name.lower():
                return self.load(path)

        for path in TEMPLATE_DIR.glob("*.yaml"):
            rubric = Rubric.from_yaml(path)
            if rubric.name.lower() == name.lower():
                return rubric

        return None

    def validate(self, path: Path) -> tuple[bool, list[str]]:
        """Validate a rubric YAML file."""
        try:
            rubric = Rubric.from_yaml(path)
            errors = rubric.validate()
            return len(errors) == 0, errors
        except Exception as e:
            return False, [str(e)]

    def score(self, goal: "Goal", rubric: Rubric) -> "RubricScore":
        """Score a goal against a rubric."""
        from goalt.rubric.models import RubricScore

        logger.info("Scoring goal '%s' with rubric '%s'", goal.name, rubric.name)

        category_scores: dict[str, float] = {}
        criterion_scores: dict[str, float] = {}
        total_score = 0.0

        for category in rubric.categories:
            cat_score = 0.0
            for subcategory in category.subcategories:
                for criterion in subcategory.criteria:
                    criterion_score = getattr(goal, criterion.name, 0.0)
                    criterion_score = min(criterion_score, criterion.max_points)
                    criterion_scores[criterion.name] = criterion_score
                    cat_score += criterion_score

            weighted_cat_score = (cat_score / max(category.max_score, 1)) * category.weight * 100
            category_scores[category.name] = weighted_cat_score
            total_score += weighted_cat_score

        return RubricScore(
            rubric_name=rubric.name,
            total_score=total_score,
            max_score=rubric.max_score,
            category_scores=category_scores,
            criterion_scores=criterion_scores,
        )
