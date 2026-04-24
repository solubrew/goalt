# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
        docid:
        name:
        description: >
            Domain definitions for planning - actions, tasks, methods.
        version: 0.0.0.0.0.0
        authority: filesystem
        security: seclvl2
        <(WT)>: -32
"""

# -*- coding: utf-8 -*
# ======================================Standard Library Modules======================================================||
from os.path import abspath, dirname, join
import datetime as dt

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


from dataclasses import dataclass, field
from typing import Any, Callable
from enum import Enum


class TruthValue(Enum):
    """Truth value for predicates."""

    TRUE = True
    FALSE = False
    UNKNOWN = None

    def __bool__(self):
        return (
            self.value is True or self.value is None
        )  # Treat UNKNOWN as True for backwards compat


@dataclass
class Predicate:
    """A predicate (atomic formula) in planning."""

    name: str
    args: tuple = field(default_factory=tuple)

    def __str__(self) -> str:
        if self.args:
            return f"{self.name}({', '.join(str(a) for a in self.args)})"
        return self.name

    def __repr__(self) -> str:
        return f"Predicate({self.name}, {self.args})"

    def __hash__(self) -> int:
        return hash((self.name, self.args))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Predicate):
            return False
        return self.name == other.name and self.args == other.args


@dataclass
class Literal:
    """A literal (possibly negated predicate)."""

    predicate: Predicate
    negated: bool = False

    def __str__(self) -> str:
        prefix = "not " if self.negated else ""
        return f"{prefix}{self.predicate}"

    def __repr__(self) -> str:
        return f"Literal({self.predicate}, negated={self.negated})"

    def __hash__(self) -> int:
        return hash((self.predicate, self.negated))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Literal):
            return False
        return self.predicate == other.predicate and self.negated == other.negated


@dataclass
class State:
    """A planning state with predicates and numeric fluents."""

    predicates: set = field(default_factory=set)
    fluents: dict = field(default_factory=dict)

    def add(self, predicate: Predicate) -> None:
        """Add a predicate to this state."""
        self.predicates.add(predicate)

    def remove(self, predicate: Predicate) -> None:
        """Remove a predicate from this state."""
        self.predicates.discard(predicate)

    def query(self, predicate: Predicate) -> bool:
        """Query if a predicate holds in this state."""
        return predicate in self.predicates

    def set_fluent(self, name: str, value: float) -> None:
        """Set a numeric fluent value."""
        self.fluents[name] = value

    def get_fluent(self, name: str, default: float = 0.0) -> float:
        """Get a fluent value."""
        return self.fluents.get(name, default)

    def copy(self) -> "State":
        """Create a copy of this state."""
        new_state = State()
        new_state.predicates = self.predicates.copy()
        new_state.fluents = self.fluents.copy()
        return new_state

    def __str__(self) -> str:
        preds = ", ".join(str(p) for p in sorted(self.predicates, key=str))
        fluents = ", ".join(f"{k}={v}" for k, v in self.fluents.items())
        parts = [p for p in [preds, fluents] if p]
        return "State({" + "; ".join(parts) + "})"

    def __eq__(self, other) -> bool:
        if not isinstance(other, State):
            return False
        return self.predicates == other.predicates and self.fluents == other.fluents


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
            pred_state = state.get(pre.predicate)
            if pred_state is None:
                return False  # Predicate doesn't exist
            if pre.params:
                # Check parameter matching
                if pred_state != pre.params:
                    return False
            # If no params, predicate exists (pred_state is not None), so continue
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


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
