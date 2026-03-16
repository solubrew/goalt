"""
PDDL (Planning Domain Definition Language) support for GoaLT.

PDDL is the de facto standard for classical planning.
Supports parsing and generating PDDL domain/problem files.
"""

from dataclasses import dataclass, field
from typing import Any
import re

from goalt.planning.domain import Domain, Action, Task, Method, Precondition, Effect
from goalt.planning.state import WorldState
from goalt.planning.planner import Planner, Plan, PlanStep, PlanStatus


@dataclass
class PDDLType:
    """PDDL type definition."""
    name: str
    parent: str | None = None


@dataclass
class PDDLPredicate:
    """PDDL predicate definition."""
    name: str
    parameters: list[tuple[str, str]] = field(default_factory=list)  # (var_name, type)
    
    def __str__(self) -> str:
        params = " ".join(f"?{n} - {t}" for n, t in self.parameters)
        return f"({self.name} {params})"


@dataclass 
class PDDLDomain:
    """
    PDDL domain representation.
    Can be parsed from PDDL files or created programmatically.
    """
    name: str = "anonymous"
    requirements: list[str] = field(default_factory=lambda: [":strips", ":typing"])
    types: dict[str, PDDLType] = field(default_factory=dict)
    predicates: list[PDDLPredicate] = field(default_factory=list)
    actions: list[Action] = field(default_factory=list)
    functions: list[str] = field(default_factory=list)  # Numeric fluents
    
    def to_pddl_string(self) -> str:
        """Generate PDDL domain file content."""
        lines = [f"(define (domain {self.name})"]
        
        # Requirements
        if self.requirements:
            lines.append(f"  (:requirements {' '.join(self.requirements)})")
        
        # Types
        if self.types:
            lines.append("  (:types")
            for t in self.types.values():
                if t.parent:
                    lines.append(f"    {t.name} - {t.parent}")
                else:
                    lines.append(f"    {t.name}")
            lines.append("  )")
        
        # Predicates
        if self.predicates:
            lines.append("  (:predicates")
            for pred in self.predicates:
                lines.append(f"    {pred}")
            lines.append("  )")
        
        # Functions (numeric fluents)
        if self.functions:
            lines.append("  (:functions")
            for func in self.functions:
                lines.append(f"    {func}")
            lines.append("  )")
        
        # Actions
        for action in self.actions:
            lines.append(f"  (:action {action.name}")
            lines.append(f"    :parameters ()")
            lines.append(f"    :precondition ")
            lines.append(f"    :effect ")
            lines.append("  )")
        
        lines.append(")")
        return "\n".join(lines)
    
    @classmethod
    def from_domain(cls, domain: Domain) -> "PDDLDomain":
        """Convert internal Domain to PDDLDomain."""
        pddl = cls(name=domain.name)
        
        # Convert actions
        for action in domain.actions:
            pddl.actions.append(action)
        
        # Convert tasks to predicates (simplified)
        for task in domain.tasks:
            pred = PDDLPredicate(
                name=task.name,
                parameters=[(k, "object") for k in task.parameters.keys()]
            )
            pddl.predicates.append(pred)
        
        return pddl
    
    def parse_pddl_file(self, content: str) -> None:
        """Parse PDDL domain file content (simplified)."""
        # Extract domain name
        match = re.search(r"\(domain\s+(\w+)\)", content)
        if match:
            self.name = match.group(1)
        
        # Extract requirements
        for req in re.findall(r":requirements\s+\(([^)]+)\)", content):
            self.requirements.extend(req.split())
        
        # Extract predicates
        pred_match = re.search(r":predicates\s+(\(.*?\))", content, re.DOTALL)
        if pred_match:
            pred_str = pred_match.group(1)
            for m in re.findall(r"\((\w+)\s*(.*?)\)", pred_str):
                name, params = m
                param_list = []
                for p in params.split():
                    if p.startswith("?"):
                        param_list.append((p[1:], "object"))
                self.predicates.append(PDDLPredicate(name, param_list))
        
        # Extract actions (simplified)
        for action_match in re.finditer(r":action\s+(\w+).*?:parameters\s+\((.*?)\)", content, re.DOTALL):
            action_name = action_match.group(1)
            params_str = action_match.group(2)
            
            action = Action(name=action_name)
            
            # Parse preconditions (very simplified)
            pre_match = re.search(r":precondition\s+\((.*?)\)", content[action_match.end():])
            if pre_match:
                # Extract predicates
                for pred in re.findall(r"\((\w+)\s*(.*?)\)", pre_match.group(1)):
                    action.preconditions.append(Precondition(pred[0]))
            
            # Parse effects
            eff_match = re.search(r":effect\s+\((.*?)\)", content[action_match.end():])
            if eff_match:
                for pred in re.findall(r"\((\w+)\s*(.*?)\)", eff_match.group(1)):
                    action.effects.append(Effect(pred[0]))
            
            self.actions.append(action)


@dataclass
class PDDLObject:
    """PDDL object (instance of a type)."""
    name: str
    type: str


@dataclass
class PDDLProblem:
    """PDDL problem definition."""
    name: str = "anonymous"
    domain: str = ""
    objects: list[PDDLObject] = field(default_factory=list)
    init: WorldState = field(default_factory=WorldState)
    goal: WorldState = field(default_factory=WorldState)
    
    def to_pddl_string(self) -> str:
        """Generate PDDL problem file content."""
        lines = [f"(define (problem {self.name})"]
        lines.append(f"  (:domain {self.domain})")
        
        # Objects
        if self.objects:
            type_groups: dict[str, list[str]] = {}
            for obj in self.objects:
                if obj.type not in type_groups:
                    type_groups[obj.type] = []
                type_groups[obj.type].append(obj.name)
            
            lines.append("  (:objects")
            for t, names in type_groups.items():
                lines.append(f"    {' '.join(names)} - {t}")
            lines.append("  )")
        
        # Init
        lines.append("  (:init")
        for pred, params in self.init.predicates.items():
            if params:
                param_str = " ".join(f"{k} - {v}" for k, v in params.items())
                lines.append(f"    ({pred} {param_str})")
            else:
                lines.append(f"    ({pred})")
        lines.append("  )")
        
        # Goal
        lines.append("  (:goal")
        goal_preds = []
        for pred, params in self.goal.predicates.items():
            if params:
                param_str = " ".join(str(v) for v in params.values())
                goal_preds.append(f"({pred} {param_str})")
            else:
                goal_preds.append(f"({pred})")
        lines.append(f"    (and {' '.join(goal_preds)})")
        lines.append("  )")
        
        lines.append(")")
        return "\n".join(lines)
    
    @classmethod
    def from_states(
        cls,
        name: str,
        domain_name: str,
        initial_state: WorldState,
        goal_state: WorldState
    ) -> "PDDLProblem":
        """Create PDDL problem from states."""
        problem = cls(name=name, domain=domain_name)
        problem.init = initial_state.copy()
        problem.goal = goal_state.copy()
        
        # Extract objects from predicates
        for pred, params in initial_state.predicates.items():
            for param_name, param_type in params.items():
                # Simple heuristic: infer types from param names
                if param_type and param_type != "self":
                    problem.objects.append(PDDLObject(param_type, param_type))
        
        return problem


class PDDLPlanner(Planner):
    """
    PDDL-style planner.
    Works with PDDLDomain and PDDLProblem representations.
    """
    
    def __init__(self, domain: PDDLDomain | Domain):
        if isinstance(domain, PDDLDomain):
            # Convert to internal domain
            internal = Domain(name=domain.name)
            internal.actions = domain.actions
            super().__init__(internal)
            self.pddl_domain = domain
        else:
            super().__init__(domain)
            self.pddl_domain = PDDLDomain.from_domain(domain)
    
    def plan(
        self,
        initial_state: WorldState,
        goal: WorldState | Task,
        **kwargs
    ) -> Plan | None:
        """Create a PDDL-style plan."""
        if isinstance(goal, Task):
            # Convert task to goal state
            goal_state = WorldState()
            goal_state.set(goal.name, goal.parameters)
        else:
            goal_state = goal
        
        # Use a simple forward-chaining planner
        return self._forward_plan(initial_state, goal_state, **kwargs)
    
    def _forward_plan(
        self,
        initial: WorldState,
        goal: WorldState,
        **kwargs
    ) -> Plan | None:
        """
        Simple forward-chaining plan search.
        In production, would use pyperplan/unified-planning.
        """
        from copy import deepcopy
        
        # Try BFS to find a plan
        visited = set()
        queue: list[tuple[WorldState, list[Action]]] = [(initial, [])]
        
        max_iterations = kwargs.get("max_iterations", 1000)
        
        for _ in range(max_iterations):
            if not queue:
                break
            
            state, actions = queue.pop(0)
            
            # Check if goal is satisfied
            if state.satisfies(goal):
                # Build plan
                plan = Plan(
                    domain=self.domain,
                    initial_state=initial.copy(),
                    goal_state=goal.copy()
                )
                for i, action in enumerate(actions):
                    plan.add_step(action)
                plan.status = PlanStatus.COMPLETED
                return plan
            
            # Encode state for visited check
            state_key = self._state_key(state)
            if state_key in visited:
                continue
            visited.add(state_key)
            
            # Try applicable actions
            for action in self.domain.actions:
                if action.applicable(state.predicates):
                    new_state = action.apply(deepcopy(state.predicates))
                    queue.append((new_state, actions + [action]))
        
        return None
    
    def _state_key(self, state: WorldState) -> str:
        """Generate a hashable key for a state."""
        preds = []
        for pred, params in sorted(state.predicates.items()):
            if params:
                p_str = " ".join(f"{k}={v}" for k, v in sorted(params.items()))
                preds.append(f"{pred}({p_str})")
            else:
                preds.append(pred)
        return "|".join(preds)
    
    def load_domain(self, filepath: str) -> PDDLDomain:
        """Load PDDL domain from file."""
        with open(filepath, 'r') as f:
            content = f.read()
        
        pddl = PDDLDomain()
        pddl.parse_pddl_file(content)
        return pddl
    
    def load_problem(self, filepath: str) -> PDDLProblem:
        """Load PDDL problem from file."""
        # Simplified - would need full parser
        with open(filepath, 'r') as f:
            content = f.read()
        
        problem = PDDLProblem()
        # Would parse init/goal here
        return problem
    
    def validate_plan(self, plan: Plan, problem: PDDLProblem) -> bool:
        """Validate plan against PDDL problem."""
        return super().validate_plan(plan, problem.goal)


# Helper functions for PDDL

def parse_pddl_domain(filepath: str) -> PDDLDomain:
    """Parse a PDDL domain file."""
    with open(filepath, 'r') as f:
        content = f.read()
    
    pddl = PDDLDomain()
    pddl.parse_pddl_file(content)
    return pddl


def generate_pddl_files(
    domain: Domain,
    initial_state: WorldState,
    goal_state: WorldState,
    domain_file: str = "domain.pddl",
    problem_file: str = "problem.pddl"
) -> tuple[str, str]:
    """Generate PDDL domain and problem files from internal representations."""
    pddl_domain = PDDLDomain.from_domain(domain)
    domain_content = pddl_domain.to_pddl_string()
    
    problem = PDDLProblem.from_states(
        name="goalt-problem",
        domain_name=domain.name,
        initial_state=initial_state,
        goal_state=goal_state
    )
    problem_content = problem.to_pddl_string()
    
    with open(domain_file, 'w') as f:
        f.write(domain_content)
    
    with open(problem_file, 'w') as f:
        f.write(problem_content)
    
    return domain_content, problem_content
