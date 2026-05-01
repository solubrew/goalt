"""Rubric models for evaluating goals and antigoals."""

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
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import yaml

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
class Criterion:
    """A single evaluation criterion within a subcategory."""

    name: str
    max_points: float
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "max_points": self.max_points,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Criterion":
        return cls(
            name=data["name"],
            max_points=data["max_points"],
            description=data.get("description", ""),
        )


@dataclass
class SubCategory:
    """A subcategory containing multiple criteria."""

    name: str
    criteria: list[Criterion] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "criteria": [c.to_dict() for c in self.criteria],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SubCategory":
        return cls(
            name=data["name"],
            criteria=[Criterion.from_dict(c) for c in data.get("criteria", [])],
        )

    def total_points(self) -> float:
        """Get total possible points for this subcategory."""
        return sum(c.max_points for c in self.criteria)


@dataclass
class Category:
    """A scoring category (e.g., Goals, Antigoals) with a weight."""

    name: str
    weight: float  # 0.0 to 1.0
    subcategories: list[SubCategory] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "weight": self.weight,
            "subcategories": [s.to_dict() for s in self.subcategories],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Category":
        return cls(
            name=data["name"],
            weight=data["weight"],
            subcategories=[
                SubCategory.from_dict(s) for s in data.get("subcategories", [])
            ],
        )

    def total_points(self) -> float:
        """Get total possible points for this category."""
        return sum(s.total_points() for s in self.subcategories)


@dataclass
class Rubric:
    """A complete rubrics for evaluating goals and antigoals."""

    name: str
    categories: list[Category] = field(default_factory=list)
    version: str = "1.0"
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "rubrics": {
                "name": self.name,
                "version": self.version,
                "description": self.description,
                "categories": [c.to_dict() for c in self.categories],
            }
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Rubric":
        rubric_data = data.get("rubrics", data)
        return cls(
            name=rubric_data["name"],
            version=rubric_data.get("version", "1.0"),
            description=rubric_data.get("description", ""),
            categories=[
                Category.from_dict(c) for c in rubric_data.get("categories", [])
            ],
        )

    @classmethod
    def from_yaml(cls, path: Path | str) -> "Rubric":
        """Load a rubrics from a YAML file."""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Rubric file not found: {path}")

        with open(path, "r") as f:
            data = yaml.safe_load(f)

        return cls.from_dict(data)

    def to_yaml(self, path: Path | str) -> None:
        """Save a rubrics to a YAML file."""
        path = Path(path)
        with open(path, "w") as f:
            yaml.dump(self.to_dict(), f, default_flow_style=False, sort_keys=False)

    def total_points(self) -> float:
        """Get total possible points for this rubrics."""
        return sum(c.total_points() * c.weight for c in self.categories)

    def validate(self) -> list[str]:
        """Validate the rubrics and return list of errors."""
        errors = []

        if not self.name:
            errors.append("Rubric name is required")

        total_weight = sum(c.weight for c in self.categories)
        if self.categories and abs(total_weight - 1.0) > 0.001:
            errors.append(f"Category weights must sum to 1.0, got {total_weight}")

        for i, cat in enumerate(self.categories):
            if not cat.name:
                errors.append(f"Category {i} is missing a name")
            if cat.weight < 0 or cat.weight > 1:
                errors.append(f"Category '{cat.name}' has invalid weight: {cat.weight}")
            for j, sub in enumerate(cat.subcategories):
                if not sub.name:
                    errors.append(f"SubCategory {j} in '{cat.name}' is missing a name")
                for k, crit in enumerate(sub.criteria):
                    if not crit.name:
                        errors.append(
                            f"Criterion {k} in '{cat.name}/{sub.name}' is missing a name"
                        )
                    if crit.max_points < 0:
                        errors.append(
                            f"Criterion '{crit.name}' has negative max_points"
                        )

        return errors

    @staticmethod
    def template() -> str:
        """Generate a template YAML rubrics."""
        return """rubrics:
  name: "My Rubric"
  version: "1.0"
  description: "Description of what this rubrics evaluates"
  categories:
    - name: "Goals"
      weight: 0.6
      subcategories:
        - name: "Completion"
          criteria:
            - name: "On-time delivery"
              max_points: 10
              description: "Goal was completed by the deadline"
            - name: "Full completion"
              max_points: 10
              description: "All planned work was completed"
        - name: "Quality"
          criteria:
            - name: "Code quality"
              max_points: 10
              description: "Code follows project standards"
            - name: "Documentation"
              max_points: 5
              description: "Proper documentation provided"
    - name: "Antigoals"
      weight: 0.4
      subcategories:
        - name: "Avoidance"
          criteria:
            - name: "Did not introduce regressions"
              max_points: 10
              description: "No regressions introduced"
            - name: "No security issues"
              max_points: 10
              description: "No security vulnerabilities"
"""


@dataclass
class CriterionScore:
    """Score for a single criterion."""

    criterion: Criterion
    points: float
    notes: str = ""

    @property
    def percentage(self) -> float:
        if self.criterion.max_points == 0:
            return 0.0
        return (self.points / self.criterion.max_points) * 100


@dataclass
class SubCategoryScore:
    """Score for a subcategory."""

    subcategory: SubCategory
    criterion_scores: list[CriterionScore]

    @property
    def total_points(self) -> float:
        return sum(cs.points for cs in self.criterion_scores)

    @property
    def max_points(self) -> float:
        return sum(cs.criterion.max_points for cs in self.criterion_scores)

    @property
    def percentage(self) -> float:
        if self.max_points == 0:
            return 0.0
        return (self.total_points / self.max_points) * 100


@dataclass
class CategoryScore:
    """Score for a category."""

    category: Category
    subcategory_scores: list[SubCategoryScore]

    @property
    def total_points(self) -> float:
        return sum(ss.total_points for ss in self.subcategory_scores)

    @property
    def max_points(self) -> float:
        return sum(ss.max_points for ss in self.subcategory_scores)

    @property
    def weighted_points(self) -> float:
        if self.max_points == 0:
            return 0.0
        return (self.total_points / self.max_points) * self.category.weight * 100

    @property
    def percentage(self) -> float:
        if self.max_points == 0:
            return 0.0
        return (self.total_points / self.max_points) * 100


@dataclass
class RubricScore:
    """Complete score for a rubrics evaluation."""

    rubric: Rubric
    category_scores: list[CategoryScore]
    notes: str = ""

    @property
    def total_points(self) -> float:
        return sum(cs.total_points for cs in self.category_scores)

    @property
    def max_points(self) -> float:
        return sum(cs.max_points for cs in self.category_scores)

    @property
    def weighted_score(self) -> float:
        """Get the weighted percentage (0-100)."""
        return sum(cs.weighted_points for cs in self.category_scores)

    @property
    def percentage(self) -> float:
        """Get the overall percentage based on actual points."""
        if self.max_points == 0:
            return 0.0
        return (self.total_points / self.max_points) * 100

    def summary(self) -> dict:
        """Get a summary dict of the score."""
        return {
            "rubrics": self.rubric.name,
            "weighted_score": round(self.weighted_score, 2),
            "total_points": round(self.total_points, 2),
            "max_points": round(self.max_points, 2),
            "categories": [
                {
                    "name": cs.category.name,
                    "weight": cs.category.weight,
                    "points": round(cs.total_points, 2),
                    "max": round(cs.max_points, 2),
                    "weighted": round(cs.weighted_points, 2),
                    "percentage": round(cs.percentage, 2),
                }
                for cs in self.category_scores
            ],
            "notes": self.notes,
        }


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
