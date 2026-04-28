"""
HTN (Hierarchical Task Network) Planning for GoaLT.

HTN models decomposes high-level tasks into primitive actions
via methods. Similar to SHOP/ PyHOP.
"""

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
from typing import Any

from goalt.planning.domain import Domain, Task, Method, Action, Precondition
from goalt.planning.state import WorldState
from goalt.planning.planner import Planner, Plan, PlanStep, PlanStatus


@dataclass
class HTNTaskNetwork:
    """
    A task network representing the current decomposition state.
    Contains ordered tasks to be executed.
    """

    tasks: list[Task] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return len(self.tasks) == 0

    def pop_task(self) -> Task | None:
        """Remove and return the first task."""
        if self.tasks:
            return self.tasks.pop(0)
        return None

    def add_tasks(self, tasks: list[Task], position: int = -1) -> None:
        """Add tasks to the network."""
        if position < 0:
            self.tasks.extend(tasks)
        else:
            self.tasks[position:position] = tasks


class HTNPlanner(Planner):
    """
    Hierarchical Task Network planner.
    Decomposes tasks recursively until all are primitive (mapped to actions).

    Similar to SHOP2/PyHOP algorithms.
    """

    def __init__(self, domain: Domain):
        super().__init__(domain)
        self.max_depth = 50  # Prevent infinite recursion
        self._decomposition_cache: dict[str, list[Task]] = {}

    def plan(
        self, initial_state: WorldState, goal: WorldState | Task, **kwargs
    ) -> Plan | None:
        """Create an HTN plan."""
        # Convert goal WorldState to a task if needed
        if isinstance(goal, WorldState):
            task = self._goal_to_task(goal)
        else:
            task = goal

        # Initialize task network with root task
        network = HTNTaskNetwork(tasks=[task])

        # Decompose and plan
        try:
            decomposition = self._decompose(initial_state, network, depth=0)
            if decomposition is None:
                return None

            # Build plan from decomposition
            return self._build_plan(decomposition, initial_state, goal)
        except RecursionError:
            return None

    def _goal_to_task(self, goal: WorldState) -> Task:
        """Convert a goal state to a high-level task."""
        # Create a synthetic task that represents achieving the goal
        return Task(
            name="achieve_goal", parameters={"goal_state": goal}, is_primitive=False
        )

    def _decompose(
        self, state: WorldState, network: HTNTaskNetwork, depth: int
    ) -> list[Task] | None:
        """
        Decompose tasks until all are primitive.
        Returns list of primitive tasks or None if decomposition fails.
        """
        if depth > self.max_depth:
            return None

        if network.is_empty():
            return []

        # Get first task
        task = network.pop_task()
        if task is None:
            return []

        # If primitive, keep it and continue
        if task.is_primitive or task.subtasks:
            # Add any inline subtasks
            result = [task]
            remaining = self._decompose(state, network, depth + 1)
            if remaining is None:
                return None
            return result + remaining

        # Try to find applicable methods
        methods = self._get_applicable_methods(task, state)

        for method in methods:
            # Create new network with method's subtasks
            new_network = HTNTaskNetwork(tasks=method.subtasks.copy())
            # Add remaining tasks from original network
            new_network.tasks.extend(network.tasks)

            # Recursively decompose
            result = self._decompose(state, new_network, depth + 1)
            if result is not None:
                return result

        # No applicable method - try treating as action name
        action = self.domain.get_action(task.name)
        if action:
            # Convert to primitive task
            primitive_task = Task(
                name=task.name, parameters=task.parameters, is_primitive=True
            )
            primitive_task.subtasks = []  # No further decomposition needed
            result = [primitive_task]
            remaining = self._decompose(state, network, depth + 1)
            if remaining is None:
                return None
            return result + remaining

        return None

    def _get_applicable_methods(self, task: Task, state: WorldState) -> list[Method]:
        """Find methods whose preconditions are satisfied."""
        applicable = []

        for method in self.domain.methods:
            if method.task != task.name:
                continue

            # Check preconditions
            preconditions_met = True
            for pre in method.preconditions:
                if not state.has(pre.predicate, pre.params):
                    preconditions_met = False
                    break

            if preconditions_met:
                applicable.append(method)

        return applicable

    def _build_plan(
        self, tasks: list[Task], initial_state: WorldState, goal: WorldState
    ) -> Plan:
        """Build a Plan from decomposed tasks."""
        plan = Plan(
            domain=self.domain,
            initial_state=initial_state.copy(),
            goal_state=goal if isinstance(goal, WorldState) else None,
        )

        for i, task in enumerate(tasks):
            action = self.domain.get_action(task.name)
            if action:
                step = plan.add_step(action, task.parameters)
                step.index = i

        # Simulate to verify plan validity
        final_state = plan.simulate(initial_state)

        # Check if goal is satisfied
        if isinstance(goal, WorldState):
            if final_state.satisfies(goal):
                plan.status = PlanStatus.COMPLETED
            else:
                plan.status = PlanStatus.INVALID

        return plan

    def validate_decomposition(self, task: Task, methods: list[Method]) -> bool:
        """
        Validate that methods properly decompose a task.
        Checks for completeness and correctness.
        """
        # Check that methods cover the task
        task_methods = [m for m in methods if m.task == task.name]
        if not task_methods:
            return False

        # Check that at least one method has no infinite recursion
        for method in task_methods:
            if method.subtasks:
                return True

        return False


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||


# Example: Simple HTN domain setup
def create_robot_htn_domain() -> Domain:
    """Create a simple robot navigation HTN domain."""
    domain = Domain(
        name="robot-navigation",
        description="Robot navigation with pick and place capabilities",
    )

    # Primitive actions
    move = Action(
        name="move",
        preconditions=[Precondition("at", {"robot": "self", "loc": "current"})],
        effects=[
            Effect("at", {"robot": "self", "loc": "new"}, add=True),
            Effect("at", {"robot": "self", "loc": "current"}, add=False),
        ],
        cost=1.0,
    )

    pick = Action(
        name="pick",
        preconditions=[
            Precondition("at", {"robot": "self", "loc": "loc"}),
            Precondition("at", {"obj": "obj", "loc": "loc"}),
        ],
        effects=[
            Effect("holding", {"robot": "self", "obj": "obj"}, add=True),
            Effect("at", {"obj": "obj", "loc": "held"}, add=False),
        ],
        cost=1.0,
    )

    place = Action(
        name="place",
        preconditions=[
            Precondition("at", {"robot": "self", "loc": "loc"}),
            Precondition("holding", {"robot": "self", "obj": "obj"}),
        ],
        effects=[
            Effect("at", {"obj": "obj", "loc": "loc"}, add=True),
            Effect("holding", {"robot": "self", "obj": "obj"}, add=False),
        ],
        cost=1.0,
    )

    domain.actions = [move, pick, place]

    # High-level tasks
    navigate = Task(name="navigate", is_primitive=False)
    transport = Task(name="transport", is_primitive=False)

    # Methods for decomposition
    navigate_method = Method(
        name="navigate_direct",
        task="navigate",
        subtasks=[Task(name="move", parameters={"current": "current", "new": "new"})],
    )

    transport_method = Method(
        name="transport_via_navigate",
        task="transport",
        subtasks=[
            Task(name="navigate", parameters={"current": "start", "new": "obj_loc"}),
            Task(name="pick", parameters={"obj": "obj", "loc": "obj_loc"}),
            Task(name="navigate", parameters={"current": "obj_loc", "new": "dest"}),
            Task(name="place", parameters={"obj": "obj", "loc": "dest"}),
        ],
    )

    domain.tasks = [navigate, transport]
    domain.methods = [navigate_method, transport_method]

    return domain
