# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
        docid:
        name:
        description: >
        Rubric manager for loading, saving, and managing rubrics.
                    Full GoaLT integration for goal setting, anti-goals, and boundary behavior
        Provides proactive intelligence for deployment compliance
        version: 0.0.0.0.0.0
        authority: filesystem
        security: seclvl2
        <(WT)>: -32
"""

# -*- coding: utf-8 -*
# ======================================Standard Library Modules======================================================||
from os.path import abspath, dirname, join
import datetime as dt
from pathlib import Path
from typing import Optional
import importlib.resources

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.rubrics.models import Rubric

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "../rubrics/_data_", ".yaml")


class AXNGoalManager:
    """Manager for AXN task goals and anti-goals."""

    def __init__(self):
        if not GOALT_AVAILABLE:
            raise ImportError("goalt package is required")

        self.task_goals: dict[str, AXNTaskGoal] = {}
        self.task_antigoals: dict[str, AXNTaskAntiGoal] = {}

    def add_task_goal(
        self,
        task: Any,
        goal_name: str = "",
        rules: list[dict] = None,
    ) -> AXNTaskGoal:
        """Add a goal for a task."""
        config = AXNTaskGoalConfig(
            task=task,
            goal_name=goal_name,
            rules=rules or [],
        )
        goal = AXNTaskGoal(config)
        self.task_goals[task.aid] = goal
        return goal

    def add_task_antigoal(
        self,
        task: Any,
        max_variance: float = 0.25,
        max_complexity: int = 10,
    ) -> AXNTaskAntiGoal:
        """Add an anti-goal for a task."""
        config = AXNTaskAntiGoalConfig(
            task=task,
            max_variance=max_variance,
            max_complexity=max_complexity,
        )
        antigoal = AXNTaskAntiGoal(config)
        self.task_antigoals[task.aid] = antigoal
        return antigoal

    def get_task_goal(self, task_id: str) -> AXNTaskGoal | None:
        """Get goal for a task."""
        return self.task_goals.get(task_id)

    def evaluate_task(self, task_id: str) -> dict:
        """Evaluate a specific task."""
        result = {"task_id": task_id}

        if task_id in self.task_goals:
            goal = self.task_goals[task_id]
            evaluation = goal.evaluate()
            result["goal"] = {
                "overall_result": evaluation.overall_result.value,
                "current_value": evaluation.current_value,
                "progress_percent": evaluation.progress_percent,
            }

        if task_id in self.task_antigoals:
            antigoal = self.task_antigoals[task_id]
            result["antigoal_result"] = antigoal.evaluate()

        return result

    def evaluate_all(self) -> dict:
        """Evaluate all tasks."""
        total = len(self.task_goals)
        passed = 0
        failed = 0
        antigoal_results = []

        for task_id, goal in self.task_goals.items():
            evaluation = goal.evaluate()
            if evaluation.overall_result == EvaluationResult.PASSED:
                passed += 1
            else:
                failed += 1

        for task_id, antigoal in self.task_antigoals.items():
            antigoal_results.append(
                {
                    "task_id": task_id,
                    **antigoal.evaluate(),
                }
            )

        return {
            "total_tasks": total,
            "goals_passed": passed,
            "goals_failed": failed,
            "success_rate": (passed / total * 100) if total > 0 else 0,
            "antigoal_results": antigoal_results,
        }


class GoalManager:
    """
    Full goal management system with goals, anti-goals, and boundaries.
    """

    def __init__(self):
        self.goals: dict[str, Goal] = {}
        self.anti_goals: dict[str, AntiGoal] = {}
        self.boundaries: dict[str, ProcessBoundary] = {}
        self.goal_definitions: dict[str, GoalDefinition] = {}
        self.anti_goal_definitions: dict[str, AntiGoalDefinition] = {}
        self.observers: list[Callable] = []
        self._goal_history: list[dict] = []

    # ==================== GOAL MANAGEMENT ====================

    def create_goal(
        self,
        name: str,
        description: str,
        target_value: float,
        unit: str,
        rules: list[dict] | None = None,
        weight: float = 1.0,
        priority: int = 1,
        tags: list[str] | None = None,
    ) -> Goal:
        """Create and register a new goal."""
        definition = GoalDefinition(
            name=name,
            description=description,
            target_value=target_value,
            unit=unit,
            rules=rules or [],
            weight=weight,
            priority=priority,
            tags=tags or [],
        )
        goal = Goal(definition=definition)
        self.goal_definitions[name] = definition
        self.goals[name] = goal
        self._record_action(
            "create_goal", {"name": name, "target": target_value, "unit": unit}
        )
        return goal

    def activate_goal(self, name: str) -> bool:
        """Activate a goal by name."""
        if name not in self.goals:
            return False
        self.goals[name].activate()
        self._record_action("activate_goal", {"name": name})
        self._notify_observers("goal_activated", self.goals[name])
        return True

    def achieve_goal(self, name: str) -> bool:
        """Mark a goal as achieved."""
        if name not in self.goals:
            return False
        self.goals[name].achieve()
        self._record_action("achieve_goal", {"name": name})
        self._notify_observers("goal_achieved", self.goals[name])
        return True

    def fail_goal(self, name: str, reason: str = "") -> bool:
        """Mark a goal as failed."""
        if name not in self.goals:
            return False
        self.goals[name].fail(reason)
        self._record_action("fail_goal", {"name": name, "reason": reason})
        self._notify_observers("goal_failed", self.goals[name])
        return True

    def add_subgoal(self, parent_name: str, child_goal: Goal) -> bool:
        """Add a subgoal to an existing goal."""
        if parent_name not in self.goals:
            return False
        child_goal.parent = self.goals[parent_name]
        self.goals[parent_name].subgoals.append(child_goal)
        self.goals[child_goal.definition.name] = child_goal
        return True

    def get_goal(self, name: str) -> Goal | None:
        return self.goals.get(name)

    def get_active_goals(self) -> list[Goal]:
        return [g for g in self.goals.values() if g.is_active]

    def get_achieved_goals(self) -> list[Goal]:
        return [g for g in self.goals.values() if g.status == GoalStatus.ACHIEVED]

    def get_failed_goals(self) -> list[Goal]:
        return [g for g in self.goals.values() if g.status == GoalStatus.FAILED]

    # ==================== ANTI-GOAL MANAGEMENT ====================

    def create_anti_goal(
        self,
        name: str,
        description: str,
        max_threshold: float,
        unit: str,
        rules: list[dict] | None = None,
        penalty: float = 1.0,
        weight: float = 1.0,
        priority: int = 1,
        tags: list[str] | None = None,
    ) -> AntiGoal:
        """Create and register a new anti-goal."""
        definition = AntiGoalDefinition(
            name=name,
            description=description,
            max_threshold=max_threshold,
            unit=unit,
            rules=rules or [],
            penalty_per_violation=penalty,
            weight=weight,
            priority=priority,
            tags=tags or [],
        )
        anti_goal = AntiGoal(definition=definition)
        self.anti_goal_definitions[name] = definition
        self.anti_goals[name] = anti_goal
        self._record_action(
            "create_anti_goal", {"name": name, "threshold": max_threshold, "unit": unit}
        )
        return anti_goal

    def activate_anti_goal(self, name: str) -> bool:
        """Activate an anti-goal."""
        if name not in self.anti_goals:
            return False
        self.anti_goals[name].activate()
        self._record_action("activate_anti_goal", {"name": name})
        self._notify_observers("anti_goal_activated", self.anti_goals[name])
        return True

    def get_anti_goal(self, name: str) -> AntiGoal | None:
        return self.anti_goals.get(name)

    def get_active_anti_goals(self) -> list[AntiGoal]:
        return [ag for ag in self.anti_goals.values() if ag.status == GoalStatus.ACTIVE]

    # ==================== BOUNDARY MANAGEMENT ====================

    def create_boundary(
        self,
        name: str,
        description: str,
        boundary_type: str,
        limit_value: float,
        unit: str,
        enforce: bool = True,
        penalty: float = 0.0,
        warning_threshold: float = 0.8,
        critical_threshold: float = 0.95,
    ) -> ProcessBoundary:
        """Create and register a new boundary."""
        boundary = ProcessBoundary(
            name=name,
            description=description,
            boundary_type=boundary_type,
            limit_value=limit_value,
            unit=unit,
            enforce=enforce,
            penalty_score=penalty,
            warning_threshold=warning_threshold,
            critical_threshold=critical_threshold,
        )
        self.boundaries[name] = boundary
        self._record_action(
            "create_boundary",
            {"name": name, "type": boundary_type, "limit": limit_value},
        )
        return boundary

    def get_boundary(self, name: str) -> ProcessBoundary | None:
        return self.boundaries.get(name)

    def get_all_boundaries(self) -> list[ProcessBoundary]:
        return list(self.boundaries.values())

    def check_boundaries(self) -> dict[str, dict]:
        """Check all boundaries and return status."""
        results = {}
        for name, boundary in self.boundaries.items():
            current = boundary.get_latest_value()
            results[name] = {
                "violated": boundary.is_violated(current),
                "warning": boundary.is_warning(current),
                "critical": boundary.is_critical(current),
                "current_value": current,
                "limit": boundary.limit_value,
                "penalty": boundary.get_penalty(current),
                "type": boundary.boundary_type,
            }
        return results

    # ==================== MEASUREMENTS ====================

    def add_measurement_to_goal(self, goal_name: str, measurement: Measurement) -> bool:
        """Add a measurement to a goal."""
        if goal_name not in self.goal_definitions:
            return False
        self.goal_definitions[goal_name].add_measurement(measurement)
        self._record_action(
            "add_measurement", {"goal": goal_name, "value": measurement.value}
        )
        return True

    def add_measurement_to_anti_goal(
        self, anti_goal_name: str, measurement: Measurement
    ) -> bool:
        """Add a measurement to an anti-goal."""
        if anti_goal_name not in self.anti_goal_definitions:
            return False
        self.anti_goal_definitions[anti_goal_name].add_measurement(measurement)
        self._record_action(
            "add_measurement", {"anti_goal": anti_goal_name, "value": measurement.value}
        )
        return True

    def add_measurement_to_boundary(
        self, boundary_name: str, measurement: Measurement
    ) -> bool:
        """Add a measurement to a boundary."""
        if boundary_name not in self.boundaries:
            return False
        self.boundaries[boundary_name].add_measurement(measurement)
        return True

    # ==================== SCORING ====================

    def calculate_goal_score(self) -> float:
        """Calculate overall goal achievement score (0-100)."""
        if not self.goals:
            return 0.0

        total_weight = 0.0
        weighted_score = 0.0

        for goal in self.goals.values():
            weight = goal.definition.weight
            total_weight += weight

            if goal.status == GoalStatus.ACHIEVED:
                weighted_score += 100.0 * weight
            elif goal.status == GoalStatus.ACTIVE:
                weighted_score += goal.progress * weight
            elif goal.status == GoalStatus.FAILED:
                weighted_score += 0.0 * weight

        return weighted_score / total_weight if total_weight > 0 else 0.0

    def calculate_anti_goal_penalty(self) -> float:
        """Calculate total anti-goal penalty score."""
        total_penalty = 0.0
        for anti_goal in self.anti_goals.values():
            if anti_goal.status == GoalStatus.ACTIVE:
                current = anti_goal.definition.get_latest_value()
                total_penalty += (
                    anti_goal.definition.get_score(current)
                    * anti_goal.definition.weight
                )
        return total_penalty

    def calculate_boundary_penalty(self) -> float:
        """Calculate total boundary penalty."""
        total_penalty = 0.0
        for boundary in self.boundaries.values():
            current = boundary.get_latest_value()
            total_penalty += boundary.get_penalty(current)
        return total_penalty

    def get_compliance_score(self) -> dict:
        """Get comprehensive compliance score."""
        goal_score = self.calculate_goal_score()
        anti_goal_penalty = self.calculate_anti_goal_penalty()
        boundary_penalty = self.calculate_boundary_penalty()

        # Compliance = Goal achievement - penalties
        compliance = max(0.0, goal_score - anti_goal_penalty - boundary_penalty)

        return {
            "goal_score": goal_score,
            "anti_goal_penalty": anti_goal_penalty,
            "boundary_penalty": boundary_penalty,
            "total_penalty": anti_goal_penalty + boundary_penalty,
            "compliance_score": compliance,
            "active_goals": len(self.get_active_goals()),
            "achieved_goals": len(self.get_achieved_goals()),
            "failed_goals": len(self.get_failed_goals()),
            "violated_anti_goals": sum(
                1
                for ag in self.anti_goals.values()
                if ag.definition.is_violated(ag.definition.get_latest_value())
            ),
            "violated_boundaries": sum(
                1
                for b in self.boundaries.values()
                if b.is_violated(b.get_latest_value())
            ),
        }

    # ==================== OBSERVERS ====================

    def add_observer(self, callback: Callable) -> None:
        """Add an observer callback."""
        self.observers.append(callback)

    def remove_observer(self, callback: Callable) -> None:
        """Remove an observer callback."""
        if callback in self.observers:
            self.observers.remove(callback)

    def _notify_observers(self, event: str, data: Any) -> None:
        for observer in self.observers:
            try:
                observer(event, data)
            except Exception:
                pass

    # ==================== HISTORY ====================

    def _record_action(self, action: str, details: dict) -> None:
        self._goal_history.append(
            {
                "timestamp": dt.datetime.now().isoformat(),
                "action": action,
                "details": details,
            }
        )

    def get_history(self) -> list[dict]:
        return self._goal_history.copy()

    def clear_history(self) -> None:
        self._goal_history.clear()

    # ==================== PERSISTENCE ====================

    def to_dict(self) -> dict:
        """Export manager state to dict."""
        return {
            "goals": {
                name: {
                    "definition": {
                        "name": g.definition.name,
                        "description": g.definition.description,
                        "target_value": g.definition.target_value,
                        "unit": g.definition.unit,
                        "progress": g.progress,
                    },
                    "status": g.status.value,
                    "achieved_at": g.achieved_at.isoformat() if g.achieved_at else None,
                }
                for name, g in self.goals.items()
            },
            "anti_goals": {
                name: {
                    "definition": {
                        "name": ag.definition.name,
                        "description": ag.definition.description,
                        "max_threshold": ag.definition.max_threshold,
                        "unit": ag.definition.unit,
                    },
                    "status": ag.status.value,
                }
                for name, ag in self.anti_goals.items()
            },
            "boundaries": {
                name: {
                    "name": b.name,
                    "boundary_type": b.boundary_type,
                    "limit_value": b.limit_value,
                    "enforce": b.enforce,
                }
                for name, b in self.boundaries.items()
            },
        }

    # ==================== PREDEFINED GOAL SETS ====================

    def apply_deployment_goals(self) -> None:
        """Apply standard deployment-related goals."""
        # Primary goals
        self.create_goal(
            name="deployment_success",
            description="Successful deployment to target environment",
            target_value=1.0,
            unit="deployment",
            weight=2.0,
            priority=1,
            tags=["deployment", "critical"],
        )
        self.create_goal(
            name="tests_pass",
            description="All tests pass",
            target_value=100.0,
            unit="percent",
            weight=1.5,
            priority=1,
            tags=["testing", "quality"],
        )
        self.create_goal(
            name="coverage_threshold",
            description="Maintain minimum code coverage",
            target_value=80.0,
            unit="percent",
            weight=1.0,
            priority=2,
            tags=["coverage", "quality"],
        )

        # Anti-goals (things to avoid)
        self.create_anti_goal(
            name="no_security_vulnerabilities",
            description="No security vulnerabilities in dependencies",
            max_threshold=0.0,
            unit="vulnerabilities",
            penalty=10.0,
            weight=2.0,
            priority=1,
            tags=["security", "critical"],
        )
        self.create_anti_goal(
            name="no_build_failures",
            description="Build should not fail",
            max_threshold=0.0,
            unit="failures",
            penalty=5.0,
            weight=1.5,
            priority=1,
            tags=["build", "critical"],
        )

        # Boundaries
        self.create_boundary(
            name="max_deployment_time",
            description="Deployment must complete within time limit",
            boundary_type="time",
            limit_value=300.0,
            unit="seconds",
            penalty=3.0,
            warning_threshold=0.8,
        )
        self.create_boundary(
            name="max_build_size",
            description="Build artifact size limit",
            boundary_type="resource",
            limit_value=100.0,
            unit="MB",
            penalty=2.0,
        )

    def apply_security_goals(self) -> None:
        """Apply security-focused goals."""
        self.create_goal(
            name="security_scan_clean",
            description="Security scans return no issues",
            target_value=0.0,
            unit="issues",
            weight=2.0,
            priority=1,
            tags=["security", "critical"],
        )
        self.create_anti_goal(
            name="no_critical_vulns",
            description="No critical vulnerabilities allowed",
            max_threshold=0.0,
            unit="critical_vulns",
            penalty=20.0,
            weight=2.0,
            priority=1,
            tags=["security", "critical"],
        )
        self.create_boundary(
            name="max_dependency_age",
            description="Dependencies must be updated",
            boundary_type="time",
            limit_value=90.0,
            unit="days",
            penalty=1.0,
        )

    def apply_quality_goals(self) -> None:
        """Apply code quality goals."""
        self.create_goal(
            name="code_coverage",
            description="Maintain high code coverage",
            target_value=85.0,
            unit="percent",
            weight=1.0,
            priority=2,
            tags=["quality", "coverage"],
        )
        self.create_goal(
            name="lint_clean",
            description="No linting errors",
            target_value=0.0,
            unit="errors",
            weight=1.0,
            priority=2,
            tags=["quality", "lint"],
        )
        self.create_anti_goal(
            name="no_technical_debt",
            description="Keep technical debt manageable",
            max_threshold=10.0,
            unit="debt_points",
            penalty=2.0,
            weight=1.0,
            priority=3,
            tags=["quality", "debt"],
        )


# ====================================================================================================================||
# GOAL MANAGER FACTORY
# ====================================================================================================================||


def create_goal_manager(preset: str = "default") -> GoalManager:
    """Factory function to create goal managers with presets."""
    manager = GoalManager()

    if preset == "deployment":
        manager.apply_deployment_goals()
    elif preset == "security":
        manager.apply_security_goals()
    elif preset == "quality":
        manager.apply_quality_goals()
    elif preset == "full":
        manager.apply_deployment_goals()
        manager.apply_security_goals()
        manager.apply_quality_goals()

    return manager


class RubricManager:
    """Manages rubrics loading, validation, and storage."""

    def __init__(self, rubrics_dir: Optional[Path] = None):
        """
        Initialize the rubrics manager.

        Args:
            rubrics_dir: Optional custom directory for user rubrics.
                        Defaults to ~/.goalt/rubrics/
        """
        self.rubrics_dir = rubrics_dir or self._get_default_rubrics_dir()
        self._ensure_rubrics_dir()

    def _get_default_rubrics_dir(self) -> Path:
        """Get the default rubrics directory."""
        home = Path.home()
        return home / ".goalt" / "rubrics"

    def _ensure_rubrics_dir(self) -> None:
        """Ensure the rubrics directory exists."""
        self.rubrics_dir.mkdir(parents=True, exist_ok=True)

    def load(self, path: Path | str) -> Rubric:
        """
        Load a rubrics from a YAML file.

        Args:
            path: Path to the YAML rubrics file

        Returns:
            Loaded Rubric object

        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the YAML is invalid
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Rubric file not found: {path}")

        rubric = Rubric.from_yaml(path)
        errors = rubric.validate()
        if errors:
            raise ValueError(f"Invalid rubrics: {', '.join(errors)}")

        return rubric

    def save(self, rubric: Rubric, path: Optional[Path | str] = None) -> Path:
        """
        Save a rubrics to a YAML file.

        Args:
            rubric: The Rubric object to save
            path: Optional path. If None, uses rubrics_dir/<name>.yaml

        Returns:
            Path where the rubrics was saved
        """
        if path is None:
            # Create safe filename from rubrics name
            safe_name = rubric.name.lower().replace(" ", "_")
            path = self.rubrics_dir / f"{safe_name}.yaml"
        else:
            path = Path(path)

        # Ensure parent directory exists
        path.parent.mkdir(parents=True, exist_ok=True)

        rubric.to_yaml(path)
        return path

    def list_user_rubrics(self) -> list[Path]:
        """List all user-defined rubrics."""
        if not self.rubrics_dir.exists():
            return []
        return sorted(self.rubrics_dir.glob("*.yaml"))

    def list_installed_rubrics(self) -> list[str]:
        """List rubrics bundled with the package."""
        try:
            rubrics = []
            # Check templates directory
            templates_path = importlib.resources.files("goalt.rubrics.templates")
            if templates_path.is_dir():
                for f in templates_path.iterdir():
                    if f.suffix == ".yaml":
                        rubrics.append(f.stem)
            return sorted(rubrics)
        except Exception:
            return []

    def list_all_rubrics(self) -> dict[str, list[str]]:
        """List all available rubrics (both user and installed)."""
        return {
            "user": [p.stem for p in self.list_user_rubrics()],
            "installed": self.list_installed_rubrics(),
        }

    def get_user_rubric(self, name: str) -> Optional[Rubric]:
        """
        Get a user rubrics by name (without extension).

        Args:
            name: Rubric name

        Returns:
            Rubric object or None if not found
        """
        path = self.rubrics_dir / f"{name}.yaml"
        if path.exists():
            return self.load(path)
        return None

    def delete_user_rubric(self, name: str) -> bool:
        """
        Delete a user rubrics by name.

        Args:
            name: Rubric name

        Returns:
            True if deleted, False if not found
        """
        path = self.rubrics_dir / f"{name}.yaml"
        if path.exists():
            path.unlink()
            return True
        return False

    def validate_yaml(self, path: Path | str) -> tuple[bool, list[str]]:
        """
        Validate a YAML rubrics file.

        Args:
            path: Path to the YAML file

        Returns:
            Tuple of (is_valid, list of errors)
        """
        path = Path(path)
        if not path.exists():
            return False, [f"File not found: {path}"]

        try:
            rubric = Rubric.from_yaml(path)
            errors = rubric.validate()
            return len(errors) == 0, errors
        except yaml.YAMLError as e:
            return False, [f"YAML parse error: {e}"]
        except Exception as e:
            return False, [str(e)]


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
