"""Rubric data models for goalt scoring."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Criterion:
    """A single scoring criterion within a subcategory."""

    name: str
    max_points: float
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "max_points": self.max_points, "description": self.description}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Criterion":
        return cls(name=data["name"], max_points=float(data["max_points"]), description=data.get("description", ""))


@dataclass
class SubCategory:
    """A grouping of related criteria within a category."""

    name: str
    criteria: list[Criterion] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "criteria": [c.to_dict() for c in self.criteria]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SubCategory":
        return cls(name=data["name"], criteria=[Criterion.from_dict(c) for c in data.get("criteria", [])])


@dataclass
class Category:
    """A scoring dimension with weighted importance."""

    name: str
    weight: float
    subcategories: list[SubCategory] = field(default_factory=list)

    @property
    def max_score(self) -> float:
        """Maximum possible score for this category."""
        return sum(sc.max_points for sc in self.subcategories for sc_item in sc.criteria for sc_item in [sc_item])

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "weight": self.weight, "subcategories": [sc.to_dict() for sc in self.subcategories]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Category":
        return cls(
            name=data["name"],
            weight=float(data["weight"]),
            subcategories=[SubCategory.from_dict(sc) for sc in data.get("subcategories", [])],
        )


@dataclass
class Rubric:
    """A complete rubric containing scoring categories."""

    name: str
    categories: list[Category] = field(default_factory=list)
    version: str = "1.0"
    description: str = ""

    @property
    def max_score(self) -> float:
        """Maximum possible weighted score."""
        return sum(c.weight * c.max_score for c in self.categories)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "categories": [c.to_dict() for c in self.categories],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Rubric":
        return cls(
            name=data["name"],
            version=data.get("version", "1.0"),
            description=data.get("description", ""),
            categories=[Category.from_dict(c) for c in data.get("categories", [])],
        )

    @classmethod
    def from_yaml(cls, path: Path) -> "Rubric":
        """Load rubric from YAML file."""
        import yaml

        with open(path) as f:
            data = yaml.safe_load(f)

        rubric_data = data.get("rubric", data)
        return cls.from_dict(rubric_data)

    def to_yaml(self, path: Path) -> None:
        """Save rubric to YAML file."""
        import yaml

        with open(path, "w") as f:
            yaml.dump({"rubric": self.to_dict()}, f, default_flow_style=False, sort_keys=False)

    def score_category(self, category_name: str, scores: dict[str, float]) -> float:
        """Calculate weighted score for a category given individual scores."""
        category = next((c for c in self.categories if c.name == category_name), None)
        if not category:
            raise ValueError(f"Category '{category_name}' not found in rubric")

        total_max = sum(c.max_points for sc in category.subcategories for c_item in sc.criteria for c_item in [c_item])
        if total_max == 0:
            return 0.0

        total_earned = sum(scores.get(c.name, 0.0) for sc in category.subcategories for c_item in sc.criteria for c_item in [c_item])

        return (total_earned / total_max) * category.weight * 100

    def validate(self) -> list[str]:
        """Validate rubric and return list of errors."""
        errors = []

        if not self.name:
            errors.append("Rubric name is required")

        total_weight = sum(c.weight for c in self.categories)
        if total_weight != 1.0 and self.categories:
            errors.append(f"Category weights sum to {total_weight}, expected 1.0")

        for i, cat in enumerate(self.categories):
            if cat.weight < 0 or cat.weight > 1:
                errors.append(f"Category '{cat.name}' has invalid weight {cat.weight}")

            if not cat.subcategories:
                errors.append(f"Category '{cat.name}' has no subcategories")

            for j, sub in enumerate(cat.subcategories):
                if not sub.criteria:
                    errors.append(f"SubCategory '{sub.name}' in '{cat.name}' has no criteria")

                for k, crit in enumerate(sub.criteria):
                    if crit.max_points < 0:
                        errors.append(f"Criterion '{crit.name}' has negative max_points")

        return errors


@dataclass
class RubricScore:
    """Result of scoring a goal against a rubric."""

    rubric_name: str
    total_score: float
    max_score: float
    category_scores: dict[str, float] = field(default_factory=dict)
    criterion_scores: dict[str, float] = field(default_factory=dict)

    @property
    def percentage(self) -> float:
        """Score as percentage of max."""
        return (self.total_score / self.max_score * 100) if self.max_score > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "rubric_name": self.rubric_name,
            "total_score": self.total_score,
            "max_score": self.max_score,
            "percentage": round(self.percentage, 2),
            "category_scores": self.category_scores,
            "criterion_scores": self.criterion_scores,
        }
