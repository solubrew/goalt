"""
GoaLT - Greatest of All Linear Time

A goal defining library using rules and measurements to define and measure goals.
Leverages Metrologic for statistics, Owl for ML aggregation, and MindOT for decision making.
"""

__version__ = "0.1.0"

# Core exports
from goalt.core import Goal, GoalDefinition, Measurement

__all__ = [
    "Goal",
    "GoalDefinition", 
    "Measurement",
    "__version__",
]
