"""
Domain definitions for planning - actions, tasks, methods.
"""

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Precondition:
    """A precondition for an action or task."""
    predicate: str
    params: dict[str, Any] = field(default_factory=dict)
    
    def __repr__(self) -> str:
        return f"Precondition({self.predicate}{self.params})"


@dataclass
class Effect:
    """An effect (change) produced by an action."""
    predicate: str
    params: dict[str, Any] = field(default_factory=dict)
    add: bool = True  # True = add/true, False = delete/false
    
    def __repr__(self) -> str:
        op = "+" if self.add else "-"
        return f"Effect({op}{self.predicate}{self.params})"


@dataclass
class Action:
    """
    A planning action (STRIPS-like).
    Similar to PDDL actions with preconditions and effects.
    """
    name: str
    preconditions: list[Precondition] = field(default_factory=list)
    effects: list[Effect] = field(default_factory=list)
    cost: float = 1.0
    weight: float = 1.0  # For GOAP heuristics
    callback: Callable | None = None  # Actual execution function
    
    def __repr__(self) -> str:
        return f"Action({self.name}, cost={self.cost})"
    
    def applicable(self, state: dict[str, dict]) -> bool:
        """Check if all preconditions are met in the given state."""
        for pre in self.preconditions:
            pred_state = state.get(pre.predicate, {})
            if pre.params:
                # Check parameter matching
                if pred_state != pre.params:
                    return False
            elif not pred_state:  # No params, just check existence
                return False
        return True
    
    def apply(self, state: dict[str, dict]) -> dict[str, dict]:
        """Apply this action's effects to a state, returning new state."""
        new_state = {k: v.copy() for k, v in state.items()}
        
        for effect in self.effects:
            if effect.add:
                new_state[effect.predicate] = effect.params.copy()
            else:
                new_state.pop(effect.predicate, None)
        
        return new_state


@dataclass
class Task:
    """
    A high-level task for HTN planning.
    Can be decomposed into subtasks via methods.
    """
    name: str
    parameters: dict[str, Any] = field(default_factory=dict)
    subtasks: list["Task"] = field(default_factory=list)
    methods: list["Method"] = field(default_factory=list)
    is_primitive: bool = False  # If true, maps to an Action
    
    def __repr__(self) -> str:
        return f"Task({self.name})"


@dataclass 
class Method:
    """
    A method for decomposing a compound task into subtasks.
    Used in HTN planning.
    """
    name: str
    task: str  # The task this method decomposes
    preconditions: list[Precondition] = field(default_factory=list)
    subtasks: list[Task] = field(default_factory=list)
    
    def __repr__(self) -> str:
        return f"Method({self.name} for {self.task})"


@dataclass
class Domain:
    """
    A planning domain containing actions and tasks.
    Similar to PDDL domain definitions.
    """
    name: str
    description: str = ""
    actions: list[Action] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)
    methods: list[Method] = field(default_factory=list)
    types: dict[str, list[str]] = field(default_factory=dict)  # Type hierarchy
    
    def __repr__(self) -> str:
        return f"Domain({self.name}, {len(self.actions)} actions)"
    
    def get_action(self, name: str) -> Action | None:
        """Get an action by name."""
        for action in self.actions:
            if action.name == name:
                return action
        return None
    
    def get_task(self, name: str) -> Task | None:
        """Get a task by name."""
        for task in self.tasks:
            if task.name == name:
                return task
        return None
    
    def add_action(self, action: Action) -> None:
        """Add an action to the domain."""
        self.actions.append(action)
    
    def add_task(self, task: Task) -> None:
        """Add a task to the domain."""
        self.tasks.append(task)
