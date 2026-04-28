# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
    docid:
    name:
    description: >
        GOAP (Goal-Oriented Action Planning) for GoaLT.
        GOAP is an AI models technique where actions have preconditions
        and effects, and models finds a sequence to reach a desired state.
        Popular in game AI and robotics.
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
from typing import Any, Callable
from heapq import heappush, heappop
from copy import deepcopy

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.planning.domain import Action, Precondition, Effect, Domain
from goalt.planning.state import WorldState
from goalt.planning.planner import Planner, Plan, PlanStep, PlanStatus

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", ".yaml")


@dataclass
class GOAPAction:
    """
    GOAP-specific action with conditions and effects.
    Similar to actions in GOAPy, with added cost and heuristic weight.
    """

    name: str
    preconditions: dict[str, Any] = field(default_factory=dict)  # Required world state
    effects: dict[str, Any] = field(default_factory=dict)  # World state changes
    cost: float = 1.0
    weight: float = 1.0  # For A* heuristic
    callback: Callable | None = None  # Execution function
    description: str = ""

    def __repr__(self) -> str:
        return f"GOAPAction({self.name}, cost={self.cost})"

    def applicable(self, state: dict[str, dict]) -> bool:
        """Check if preconditions are met."""
        for pred, required_params in self.preconditions.items():
            if pred not in state:
                return False
            if required_params:
                current = state[pred]
                if isinstance(required_params, dict):
                    for k, v in required_params.items():
                        if current.get(k) != v:
                            return False
                elif required_params != current:
                    return False
        return True

    def apply(self, state: dict[str, dict]) -> dict[str, dict]:
        """Apply this action's effects to the state."""
        new_state = {k: v.copy() for k, v in state.items()}

        for pred, params in self.effects.items():
            if params is None or params == {}:
                # Simple predicate (true/false)
                new_state[pred] = {}
            elif isinstance(params, dict):
                new_state[pred] = params.copy()
            else:
                new_state[pred] = {"value": params}

        return new_state

    @classmethod
    def from_action(cls, action: Action) -> "GOAPAction":
        """Convert from generic Action to GOAPAction."""
        preconditions = {}
        for pre in action.preconditions:
            preconditions[pre.predicate] = pre.params if pre.params else {}

        effects = {}
        for eff in action.effects:
            if eff.add:
                effects[eff.predicate] = eff.params if eff.params else {}
            else:
                effects[eff.predicate] = None  # Delete predicate

        return cls(
            name=action.name,
            preconditions=preconditions,
            effects=effects,
            cost=action.cost,
            weight=action.weight,
            callback=action.callback,
        )


@dataclass
class GOAPGoal:
    """
    A GOAP goal represented as desired world state.
    """

    name: str
    conditions: dict[str, Any] = field(default_factory=dict)  # Desired predicates
    priority: float = 1.0  # Higher = more important
    required: bool = True  # Must be achieved?

    def __repr__(self) -> str:
        return f"GOAPGoal({self.name}, priority={self.priority})"

    def satisfied(self, state: dict[str, dict]) -> bool:
        """Check if goal is satisfied in given state."""
        for pred, required_params in self.conditions.items():
            if pred not in state:
                return False
            if required_params:
                current = state[pred]
                if isinstance(required_params, dict):
                    for k, v in required_params.items():
                        if current.get(k) != v:
                            return False
                elif required_params != current:
                    return False
        return True

    def heuristic(self, state: dict[str, dict]) -> float:
        """
        Heuristic: count unsatisfied conditions.
        Used in A* search.
        """
        if self.satisfied(state):
            return 0.0

        count = 0
        for pred, required_params in self.conditions.items():
            if pred not in state:
                count += 1
            elif required_params:
                current = state[pred]
                if isinstance(required_params, dict):
                    for k, v in required_params.items():
                        if current.get(k) != v:
                            count += 1
                elif required_params != current:
                    count += 1

        return float(count)


class GOAPPlanner(Planner):
    """
    Goal-Oriented Action Planning (GOAP) planner.
    Uses A* search with goal-directed heuristics.

    Popular in game AI (e.g., F.E.A.R., RPGs) and simple robotics.
    """

    def __init__(self, domain: Domain):
        super().__init__(domain)
        # Convert actions to GOAP format
        self.goap_actions: dict[str, GOAPAction] = {}
        for action in domain.actions:
            self.goap_actions[action.name] = GOAPAction.from_action(action)

    def plan(
        self, initial_state: WorldState, goal: WorldState | GOAPGoal, **kwargs
    ) -> Plan | None:
        """Create a GOAP plan using A* search."""
        # Convert to GOAPGoal if needed
        if isinstance(goal, WorldState):
            conditions = {}
            for pred, params in goal.predicates.items():
                conditions[pred] = params if params else {}
            goap_goal = GOAPGoal(name="goal", conditions=conditions)
        else:
            goap_goal = goal

        # A* search
        return self._a_star_search(initial_state, goap_goal, **kwargs)

    def _a_star_search(
        self,
        initial: WorldState,
        goal: GOAPGoal,
        max_iterations: int = 1000,
        debug: bool = False,
    ) -> Plan | None:
        """
        A* search for GOAP models.
        """
        # Priority queue: (f_score, g_score, state_key, state, path)
        start_state = initial.predicates
        start_key = self._state_key(start_state)

        # g = cost so far, h = heuristic
        g_score = {start_key: 0.0}
        f_score = {start_key: goal.heuristic(start_state)}

        # Priority queue entries: (f_score, counter, state_key, state, path)
        counter = 0
        open_set: list[tuple[float, int, str, dict, list[tuple[str, dict]]]] = []
        heappush(open_set, (f_score[start_key], counter, start_key, start_state, []))

        visited = set()

        for _ in range(max_iterations):
            if not open_set:
                break

            _, _, current_key, current_state, path = heappop(open_set)

            if current_key in visited:
                continue
            visited.add(current_key)

            # Check if goal reached
            if goal.satisfied(current_state):
                return self._build_plan(path, initial, goal)

            # Try all applicable actions
            for action_name, action in self.goap_actions.items():
                if action.applicable(current_state):
                    # Apply action
                    new_state = action.apply(current_state)
                    new_key = self._state_key(new_state)

                    # Calculate scores
                    tentative_g = g_score.get(current_key, float("inf")) + action.cost

                    if new_key not in g_score or tentative_g < g_score[new_key]:
                        g_score[new_key] = tentative_g
                        h = goal.heuristic(new_state)
                        f = tentative_g + h

                        new_path = path + [(action_name, action.preconditions)]
                        counter += 1
                        heappush(open_set, (f, counter, new_key, new_state, new_path))

        if debug:
            logma.debug(f"GOAP: No plan found after {max_iterations} iterations")
        return None

    def _state_key(self, state: dict[str, dict]) -> str:
        """Generate hashable key for state."""
        items = []
        for pred, params in sorted(state.items()):
            if params:
                p_str = " ".join(f"{k}={v}" for k, v in sorted(params.items()))
                items.append(f"{pred}({p_str})")
            else:
                items.append(pred)
        return "|".join(items)

    def _build_plan(
        self, path: list[tuple[str, dict]], initial: WorldState, goal: GOAPGoal
    ) -> Plan:
        """Build a Plan from the A* path."""
        plan = Plan(domain=self.domain, initial_state=initial.copy(), goal_state=None)

        # Convert goal conditions to WorldState
        goal_ws = WorldState()
        for pred, params in goal.conditions.items():
            goal_ws.set(pred, params if params else {})
        plan.goal_state = goal_ws

        for i, (action_name, _) in enumerate(path):
            action = self.domain.get_action(action_name)
            if action:
                step = plan.add_step(action)
                step.index = i

        plan.status = PlanStatus.COMPLETED
        return plan

    def plan_to_goal(
        self, initial_state: WorldState, goal_conditions: dict[str, Any], **kwargs
    ) -> Plan | None:
        """
        Convenience method for quick GOAP models.

        Args:
            initial_state: Starting world state
            goal_conditions: Dict of desired predicates
        """
        goal = GOAPGoal(name="temp", conditions=goal_conditions)
        return self.plan(initial_state, goal, **kwargs)


# Example: Creating GOAP actions for a game character


def create_game_goap_actions() -> list[GOAPAction]:
    """Create example GOAP actions for a game AI."""

    actions = [
        # Movement actions
        GOAPAction(
            name="move_to",
            preconditions={"at": {"location": "current"}},
            effects={"at": {"location": "target"}},
            cost=2.0,
            description="Move to a location",
        ),
        # Combat actions
        GOAPAction(
            name="attack",
            preconditions={"has_weapon": {}, "in_range": {"target": "enemy"}},
            effects={"health": {"target": "enemy", "value": "damage"}},
            cost=1.0,
            description="Attack the enemy",
        ),
        GOAPAction(
            name="reload",
            preconditions={"has_weapon": {}},
            effects={"ammo": {"value": "full"}},
            cost=3.0,
            description="Reload weapon",
        ),
        # Resource actions
        GOAPAction(
            name="pickup_health",
            preconditions={"at": {"item": "health_pack"}},
            effects={"health": {"value": 100}},
            cost=1.0,
            description="Pick up health pack",
        ),
        GOAPAction(
            name="pickup_ammo",
            preconditions={"at": {"item": "ammo_box"}},
            effects={"ammo": {"value": "full"}},
            cost=1.0,
            description="Pick up ammo",
        ),
        # Status actions
        GOAPAction(
            name="hide",
            preconditions={"at": {"location": "cover"}},
            effects={"hidden": {}},
            cost=1.0,
            description="Hide in cover",
        ),
    ]

    return actions


# Example: Using GOAP for NPC behavior


class NPC:
    """Example NPC using GOAP for behavior models."""

    def __init__(self, planner: GOAPPlanner):
        self.planner = planner
        self.state = WorldState()
        self.plan: Plan | None = None

    def update(self, goal_conditions: dict[str, Any]) -> None:
        """Update NPC to achieve goal."""
        self.plan = self.planner.plan_to_goal(self.state, goal_conditions)

    def execute(self) -> bool:
        """Execute current plan."""
        if not self.plan:
            return False

        # Would execute steps here
        return True


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
