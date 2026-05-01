"""Unit tests for the rubrics module."""

import pytest
import tempfile
from pathlib import Path

from goalt.rubrics.models import (
    Criterion,
    SubCategory,
    Category,
    Rubric,
    RubricScore,
    CategoryScore,
    SubCategoryScore,
    CriterionScore,
)


class TestCriterion:
    """Tests for Criterion model."""

    def test_create_criterion(self):
        c = Criterion(name="Test", max_points=10, description="Test criterion")
        assert c.name == "Test"
        assert c.max_points == 10
        assert c.description == "Test criterion"

    def test_criterion_to_dict(self):
        c = Criterion(name="Test", max_points=10, description="Desc")
        d = c.to_dict()
        assert d == {"name": "Test", "max_points": 10, "description": "Desc"}

    def test_criterion_from_dict(self):
        d = {"name": "Test", "max_points": 5, "description": "A test"}
        c = Criterion.from_dict(d)
        assert c.name == "Test"
        assert c.max_points == 5
        assert c.description == "A test"


class TestSubCategory:
    """Tests for SubCategory model."""

    def test_create_subcategory(self):
        c = Criterion(name="Test", max_points=10)
        sc = SubCategory(name="Quality", criteria=[c])
        assert sc.name == "Quality"
        assert len(sc.criteria) == 1

    def test_total_points(self):
        sc = SubCategory(
            name="Test",
            criteria=[
                Criterion(name="A", max_points=10),
                Criterion(name="B", max_points=5),
            ],
        )
        assert sc.total_points() == 15


class TestCategory:
    """Tests for Category model."""

    def test_create_category(self):
        cat = Category(name="Goals", weight=0.6)
        assert cat.name == "Goals"
        assert cat.weight == 0.6

    def test_category_total_points(self):
        cat = Category(
            name="Goals",
            weight=0.6,
            subcategories=[
                SubCategory(
                    name="Test",
                    criteria=[Criterion(name="A", max_points=10)],
                ),
            ],
        )
        assert cat.total_points() == 10


class TestRubric:
    """Tests for Rubric model."""

    def test_create_rubric(self):
        r = Rubric(name="Test Rubric")
        assert r.name == "Test Rubric"
        assert r.version == "1.0"
        assert len(r.categories) == 0

    def test_rubric_from_dict(self):
        data = {
            "rubrics": {
                "name": "Test",
                "version": "1.0",
                "categories": [
                    {
                        "name": "Goals",
                        "weight": 0.6,
                        "subcategories": [
                            {
                                "name": "Completion",
                                "criteria": [{"name": "On-time", "max_points": 10}],
                            }
                        ],
                    }
                ],
            }
        }
        r = Rubric.from_dict(data)
        assert r.name == "Test"
        assert len(r.categories) == 1
        assert r.categories[0].name == "Goals"
        assert r.categories[0].weight == 0.6
        assert len(r.categories[0].subcategories) == 1

    def test_rubric_from_yaml(self):
        import yaml

        content = """rubrics:
  name: "YAML Rubric"
  version: "1.0"
  categories:
    - name: "Goals"
      weight: 0.7
      subcategories:
        - name: "Test"
          criteria:
            - name: "A"
              max_points: 10
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            f.flush()
            r = Rubric.from_yaml(f.name)

        assert r.name == "YAML Rubric"
        Path(f.name).unlink()

    def test_rubric_validate_valid(self):
        r = Rubric(
            name="Valid",
            categories=[
                Category(name="A", weight=0.5),
                Category(name="B", weight=0.5),
            ],
        )
        errors = r.validate()
        assert len(errors) == 0

    def test_rubric_validate_invalid_weights(self):
        r = Rubric(
            name="Invalid",
            categories=[
                Category(name="A", weight=0.3),
                Category(name="B", weight=0.3),
            ],
        )
        errors = r.validate()
        assert len(errors) > 0
        assert any("weight" in e.lower() for e in errors)

    def test_rubric_template(self):
        template = Rubric.template()
        assert 'name: "My Rubric"' in template
        assert "categories:" in template
        assert "Goals" in template
        assert "Antigoals" in template

    def test_rubric_to_yaml(self):
        r = Rubric(
            name="Test",
            categories=[
                Category(
                    name="Goals",
                    weight=1.0,
                    subcategories=[
                        SubCategory(
                            name="Test",
                            criteria=[Criterion(name="A", max_points=10)],
                        )
                    ],
                )
            ],
        )
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            r.to_yaml(f.name)
            import yaml

            with open(f.name) as rf:
                data = yaml.safe_load(rf)
        Path(f.name).unlink()
        assert data["rubrics"]["name"] == "Test"


class TestRubricScore:
    """Tests for RubricScore model."""

    def test_criterion_score_percentage(self):
        c = Criterion(name="Test", max_points=10)
        cs = CriterionScore(criterion=c, points=7.5)
        assert cs.percentage == 75.0

    def test_subcategory_score(self):
        sc = SubCategory(
            name="Test",
            criteria=[
                Criterion(name="A", max_points=10),
                Criterion(name="B", max_points=5),
            ],
        )
        ssc = SubCategoryScore(
            subcategory=sc,
            criterion_scores=[
                CriterionScore(criterion=sc.criteria[0], points=10),
                CriterionScore(criterion=sc.criteria[1], points=5),
            ],
        )
        assert ssc.total_points == 15
        assert ssc.max_points == 15
        assert ssc.percentage == 100.0

    def test_category_score_weighted(self):
        cat = Category(name="Goals", weight=0.6)
        sc = SubCategory(name="Test", criteria=[Criterion(name="A", max_points=10)])
        csc = CategoryScore(
            category=cat,
            subcategory_scores=[
                SubCategoryScore(
                    subcategory=sc,
                    criterion_scores=[
                        CriterionScore(criterion=sc.criteria[0], points=8)
                    ],
                )
            ],
        )
        # 8/10 = 80%, weighted by 0.6 = 48
        assert csc.percentage == 80.0
        assert csc.weighted_points == 48.0

    def test_rubric_score_summary(self):
        r = Rubric(
            name="Test",
            categories=[
                Category(
                    name="Goals",
                    weight=1.0,
                    subcategories=[
                        SubCategory(
                            name="Test",
                            criteria=[Criterion(name="A", max_points=10)],
                        )
                    ],
                )
            ],
        )
        rs = RubricScore(
            rubric=r,
            category_scores=[
                CategoryScore(
                    category=r.categories[0],
                    subcategory_scores=[
                        SubCategoryScore(
                            subcategory=r.categories[0].subcategories[0],
                            criterion_scores=[
                                CriterionScore(
                                    criterion=r.categories[0]
                                    .subcategories[0]
                                    .criteria[0],
                                    points=8,
                                )
                            ],
                        )
                    ],
                )
            ],
        )
        summary = rs.summary()
        assert summary["rubrics"] == "Test"
        assert summary["total_points"] == 8
        assert summary["max_points"] == 10
        assert summary["weighted_score"] == 80.0
