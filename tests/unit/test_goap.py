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
        assert ws.values == {}
    
    def test_get_set(self):
        """Test get and set operations."""
        ws = WorldState()
        ws.set("key1", True)
        
        assert ws.get("key1") == True
        assert ws.get("missing", "default") == "default"
    
    def test_bracket_notation(self):
        """Test bracket notation."""
        ws = WorldState()
        ws["key1"] = "value1"
        
        assert ws["key1"] == "value1"
        assert "key1" in ws
    
    def test_copy(self):
        """Test copying a world state."""
        ws = WorldState({"a": 1, "b": 2})
        ws_copy = ws.copy()
        
        ws_copy["a"] = 100
        
        assert ws["a"] == 1  # Original unchanged
        assert ws_copy["a"] == 100
    
    def test_hash(self):
        """Test hashing."""
        ws1 = WorldState({"a": 1, "b": 2})
        ws2 = WorldState({"b": 2, "a": 1})
        
        assert hash(ws1) == hash(ws2)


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
    
    def test_action_applicable(self):
        """Test checking action applicability."""
        action = GOAPAction(
            name="pickup",
            preconditions={"at": True, "holding": False},
            effects={"holding": True},
        )
        
        # Applicable state
        state = {"at": True, "holding": False}
        assert action.applicable(state)
        
        # Not applicable - wrong value
        state2 = {"at": True, "holding": True}
        assert not action.applicable(state2)
        
        # Not applicable - missing key
        state3 = {"at": True}
        assert not action.applicable(state3)
    
    def test_action_apply(self):
        """Test applying action effects."""
        action = GOAPAction(
            name="pickup",
            preconditions={},
            effects={"holding": True, "at": False},
        )
        
        state = {"at": True, "holding": False}
        new_state = action.apply(state)
        
        assert new_state["holding"] == True
        assert new_state["at"] == False
        assert state["at"] == True  # Original unchanged
    
    def test_from_action(self):
        """Test converting from domain Action."""
        from goalt.planning.domain import Action, Effect, Predicate, Literal
        
        action = Action(
            name="test",
            preconditions=[Literal(Predicate("ready", ()))],
            effects=[Effect("add", Predicate("done", ()))]
        )
        
        goap = GOAPAction.from_action(action)
        
        assert goap.name == "test"


class TestGOAPPlanner:
    """Test GOAP planner."""
    
    @pytest.fixture
    def simple_planner(self):
        """Create a simple GOAP planner."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        
        # Add robot actions
        domain.add_action(GOAPAction(
            name="move",
            preconditions={"robot_at": "current"},
            effects={"robot_at": "target"},
            cost=1.0
        ))
        
        domain.add_action(GOAPAction(
            name="pick",
            preconditions={"robot_at": "obj_loc", "holding": False},
            effects={"holding": True},
            cost=1.0
        ))
        
        domain.add_action(GOAPAction(
            name="place",
            preconditions={"robot_at": "target", "holding": True},
            effects={"holding": False},
            cost=1.0
        ))
        
        return GOAPPlanner(domain)
    
    def test_create_planner(self):
        """Test creating a GOAP planner."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        planner = GOAPPlanner(domain)
        
        assert planner is not None
    
    def test_plan_with_goal(self):
        """Test planning to achieve a specific goal."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        
        # Action that achieves goal directly
        domain.add_action(GOAPAction(
            name="achieve_goal",
            preconditions={},
            effects={"goal_reached": True},
            cost=1.0
        ))
        
        planner = GOAPPlanner(domain)
        initial = WorldState()
        goal = GOAPGoal(name="goal", conditions={"goal_reached": True})
        
        plan = planner.plan(initial, goal)
        
        assert plan is not None
        assert len(plan.steps) >= 1
    
    def test_plan_failure(self):
        """Test that planning fails when no path exists."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        
        # Action that requires something impossible
        domain.add_action(GOAPAction(
            name="impossible",
            preconditions={"impossible_condition": True},
            effects={"goal": True},
        ))
        
        planner = GOAPPlanner(domain)
        initial = WorldState()
        goal = GOAPGoal(name="goal", conditions={"goal": True})
        
        plan = planner.plan(initial, goal)
        
        # Should fail to find plan
        assert plan is None
    
    def test_heuristic(self):
        """Test heuristic calculation."""
        goal = GOAPGoal(name="test", conditions={"a": True, "b": True, "c": False, "d": True})
        
        state = {"a": True, "b": False, "c": True}
        
        h = goal.heuristic(state)
        
        assert h == 3  # b, c, and d are wrong/missing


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
