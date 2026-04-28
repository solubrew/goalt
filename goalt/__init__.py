"""
GoaLT - Greatest of All Linear Time

A goal defining library using rules and measurements to define and measure goals.
Leverages Metrologic for statistics, Owl for ML aggregation, and MindOT for decision making.

Planning Module:
- HTN (Hierarchical Task Network) planning via goalt.planning.htn
- PDDL (Planning Domain Definition Language) support via goalt.planning.pddl
- GOAP (Goal-Oriented Action Planning) via goalt.planning.goap
"""

__version__ = "0.1.0"

# Core exports - Goal models
from goalt.goals.goals import (
    Goal,
    GoalDefinition,
    GoalStatus,
    Measurement,
    ProcessBoundary,
    AntiGoalDefinition,
    AntiGoal,
)

# Evaluator exports
from goalt.evaluation.evaluator import GoalEvaluator, EvaluationResult, generate_report

# Manager exports
from goalt.goals.manager import GoalManager, create_goal_manager

# Loader exports
from goalt.loader import load_goal_from_yaml, load_goals_from_directory

# Planning exports
from goalt.planning import (
    Domain,
    Action,
    Task,
    Method,
    Precondition,
    Effect,
    WorldState,
    StateDelta,
    Planner,
    Plan,
    PlanStep,
    Executor,
    ExecutionResult,
    HTNPlanner,
    HTNTaskNetwork,
    PDDLDomain,
    PDDLProblem,
    PDDLPlanner,
    GOAPPlanner,
    GOAPAction,
    GOAPGoal,
)

__all__ = [
    # Version
    "__version__",
    # Core - Goal models
    "Goal",
    "GoalDefinition",
    "GoalStatus",
    "Measurement",
    "ProcessBoundary",
    "AntiGoalDefinition",
    "AntiGoal",
    # Evaluator
    "GoalEvaluator",
    "EvaluationResult",
    "generate_report",
    # Manager
    "GoalManager",
    "create_goal_manager",
    # Loader
    "load_goal_from_yaml",
    "load_goals_from_directory",
    # Planning - Domain
    "Domain",
    "Action",
    "Task",
    "Method",
    "Precondition",
    "Effect",
    # Planning - State
    "WorldState",
    "StateDelta",
    # Planning - Core
    "Planner",
    "Plan",
    "PlanStep",
    "Executor",
    "ExecutionResult",
    # Planning - HTN
    "HTNPlanner",
    "HTNTaskNetwork",
    # Planning - PDDL
    "PDDLDomain",
    "PDDLProblem",
    "PDDLPlanner",
    # Planning - GOAP
    "GOAPPlanner",
    "GOAPAction",
    "GOAPGoal",
]
