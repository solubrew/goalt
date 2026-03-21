"""
Test GOAP planning module.
"""

import pytest
from goalt.planning.goap import GOAPAction, GOAPPlanner
from goalt.planning.state import WorldState
from goalt.planning import GOAPGoal, Plan


class TestWorldState:
    """Test WorldState functionality."""
    
    def test_create_world_state(self):
        """Test creating a world state."""
        ws = WorldState()
        assert ws.predicates == {}
    
    def test_get_set(self):
        """Test get and set operations."""
        ws = WorldState()
        ws.set("key1")
        
        assert ws.get("key1") == {}
        assert ws.get("missing", "default") == "default"
    
    def test_copy(self):
        """Test copying a world state."""
        ws = WorldState(predicates={"a": {}, "b": {}})
        ws_copy = ws.copy()
        
        ws_copy.predicates["a"] = "modified"
        
        assert ws.predicates["a"] == {}  # Original unchanged
    
    def test_has(self):
        """Test has method."""
        ws = WorldState()
        ws.set("at", {"robot": "loc1"})
        
        assert ws.has("at", {"robot": "loc1"})
        assert not ws.has("at", {"robot": "loc2"})
        assert not ws.has("missing")


class TestGOAPAction:
    """Test GOAPAction functionality."""
    
    def test_create_action(self):
        """Test creating a GOAP action."""
        action = GOAPAction(
            name="pickup",
            preconditions={"at": True, "holding": False},
            effects={"holding": True},
            cost=1.0
        )
        
        assert action.name == "pickup"
        assert action.cost == 1.0
    
    def test_action_cost(self):
        """Test action has cost."""
        action = GOAPAction(
            name="test",
            preconditions={},
            effects={},
            cost=5.0
        )
        
        assert action.cost == 5.0
    
    def test_action_repr(self):
        """Test action string representation."""
        action = GOAPAction(
            name="move",
            preconditions={},
            effects={}
        )
        
        assert "move" in repr(action)


class TestGOAPPlanner:
    """Test GOAP planner."""
    
    def test_create_planner(self):
        """Test creating a GOAP planner."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        planner = GOAPPlanner(domain)
        
        assert planner is not None
    
    def test_planner_has_actions(self):
        """Test planner has actions dict."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        planner = GOAPPlanner(domain)
        
        assert hasattr(planner, 'goap_actions')
    
    def test_planner_max_iterations(self):
        """Test planner max iterations in plan method."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        planner = GOAPPlanner(domain)
        
        # max_iterations is a parameter in the plan() method
        # Check planner has the plan method
        assert hasattr(planner, 'plan')


class TestGOAPGoal:
    """Test GOAPGoal."""
    
    def test_create_goal(self):
        """Test creating a GOAP goal."""
        goal = GOAPGoal(
            name="test_goal",
            conditions={"holding": True},
            priority=2.0
        )
        
        assert goal.name == "test_goal"
        assert goal.priority == 2.0
    
    def test_goal_satisfied(self):
        """Test checking if goal is satisfied."""
        goal = GOAPGoal(name="test", conditions={"holding": True})
        
        state = {"holding": True}
        assert goal.satisfied(state)
        
        state2 = {"holding": False}
        assert not goal.satisfied(state2)
    
    def test_goal_repr(self):
        """Test string representation."""
        goal = GOAPGoal(name="test", priority=1.5)
        
        assert "test" in repr(goal)


class TestGOAPGoal:
    """Test GOAPGoal."""
    
    def test_create_goal(self):
        """Test creating a GOAP goal."""
        goal = GOAPGoal(
            name="test_goal",
            conditions={"holding": True},
            priority=2.0
        )
        
        assert goal.name == "test_goal"
        assert goal.priority == 2.0
    
    def test_goal_satisfied(self):
        """Test checking if goal is satisfied."""
        goal = GOAPGoal(name="test", conditions={"holding": True})
        
        state = {"holding": True}
        assert goal.satisfied(state)
        
        state2 = {"holding": False}
        assert not goal.satisfied(state2)
    
    def test_goal_repr(self):
        """Test string representation."""
        goal = GOAPGoal(name="test", priority=1.5)
        
        assert "test" in repr(goal)
        assert "1.5" in repr(goal)


class TestPlan:
    """Test Plan."""
    
    def test_create_plan(self):
        """Test creating a plan."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        plan = Plan(domain=domain, initial_state=WorldState())
        
        assert plan is not None
    
    def test_add_step(self):
        """Test adding steps to plan."""
        from goalt.planning.domain import Domain, Action
        
        domain = Domain(name="test")
        domain.add_action(Action(name="test_action"))
        
        plan = Plan(domain=domain, initial_state=WorldState())
        step = plan.add_step(domain.get_action("test_action"))
        
        assert step is not None
