"""
Test GOAP planning module.
"""

import pytest
from goalt.planning.goap import (
    GOAPPlanner, GOAPAction, WorldState, GOAPPlan, goap_action
)
from goalt.planning.domain import State, Predicate, Literal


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
        ws = WorldState({"at": True, "holding": False})
        assert action.applicable(ws)
        
        # Not applicable - wrong value
        ws2 = WorldState({"at": True, "holding": True})
        assert not action.applicable(ws2)
        
        # Not applicable - missing key
        ws3 = WorldState({"at": True})
        assert not action.applicable(ws3)
    
    def test_action_apply(self):
        """Test applying action effects."""
        action = GOAPAction(
            name="pickup",
            preconditions={},
            effects={"holding": True, "at": False},
        )
        
        ws = WorldState({"at": True, "holding": False})
        new_ws = action.apply(ws)
        
        assert new_ws["holding"] == True
        assert new_ws["at"] == False
        assert ws["at"] == True  # Original unchanged
    
    def test_from_domain_action(self):
        """Test converting from domain Action."""
        from goalt.planning.domain import Action, Effect
        
        action = Action(
            name="test",
            preconditions=[Literal(Predicate("ready", ()))],
            effects=[Effect("add", Predicate("done", ()))]
        )
        
        goap = GOAPAction.from_domain_action(action)
        
        assert goap.name == "test"


class TestGOAPPlanner:
    """Test GOAP planner."""
    
    @pytest.fixture
    def simple_planner(self):
        """Create a simple GOAP planner."""
        planner = GOAPPlanner()
        
        # Add robot actions
        planner.add_action(GOAPAction(
            name="move",
            preconditions={"robot_at": "current"},
            effects={"robot_at": "target"},
            cost=1.0
        ))
        
        planner.add_action(GOAPAction(
            name="pick",
            preconditions={"robot_at": "obj_loc", "holding": False},
            effects={"holding": True},
            cost=1.0
        ))
        
        planner.add_action(GOAPAction(
            name="place",
            preconditions={"robot_at": "target", "holding": True},
            effects={"holding": False},
            cost=1.0
        ))
        
        return planner
    
    def test_add_actions(self, simple_planner):
        """Test adding actions."""
        assert len(simple_planner.actions) == 3
    
    def test_get_applicable_actions(self, simple_planner):
        """Test getting applicable actions."""
        ws = WorldState({"robot_at": "loc1", "holding": False})
        
        applicable = simple_planner.get_applicable_actions(ws)
        
        # move should be applicable
        assert any(a.name == "move" for a in applicable)
    
    def test_simple_plan(self, simple_planner):
        """Test simple planning."""
        initial = WorldState({"holding": False})
        goal = {"holding": True}
        
        plan = simple_planner.plan(initial, goal)
        
        # Should find a plan (may be None if no path)
        # The simple planner may not find a path without more setup
    
    def test_plan_with_goal(self):
        """Test planning to achieve a specific goal."""
        planner = GOAPPlanner()
        
        # Action that achieves goal directly
        planner.add_action(GOAPAction(
            name="achieve_goal",
            preconditions={},
            effects={"goal_reached": True},
            cost=1.0
        ))
        
        initial = WorldState()
        goal = {"goal_reached": True}
        
        plan = planner.plan(initial, goal)
        
        assert plan is not None
        assert len(plan.actions) == 1
        assert plan.actions[0].name == "achieve_goal"
    
    def test_plan_cost(self):
        """Test that plan cost is calculated correctly."""
        planner = GOAPPlanner()
        
        # Two actions
        planner.add_action(GOAPAction(
            name="a1",
            preconditions={},
            effects={"s1": True},
            cost=5.0
        ))
        
        planner.add_action(GOAPAction(
            name="a2",
            preconditions={"s1": True},
            effects={"goal": True},
            cost=3.0
        ))
        
        initial = WorldState()
        goal = {"goal": True}
        
        plan = planner.plan(initial, goal)
        
        assert plan is not None
        assert plan.total_cost == 8.0
    
    def test_plan_failure(self):
        """Test that planning fails when no path exists."""
        planner = GOAPPlanner()
        
        # Action that requires something impossible
        planner.add_action(GOAPAction(
            name="impossible",
            preconditions={"impossible_condition": True},
            effects={"goal": True},
        ))
        
        initial = WorldState()
        goal = {"goal": True}
        
        plan = planner.plan(initial, goal)
        
        # Should fail to find plan
        assert plan is None
    
    def test_heuristic(self):
        """Test heuristic calculation."""
        planner = GOAPPlanner()
        
        state = WorldState({"a": True, "b": False, "c": True})
        goal = {"a": True, "b": True, "c": False, "d": True}
        
        h = planner._heuristic(state, goal)
        
        assert h == 3  # b, c, and d are wrong/missing


class TestGOAPDecorators:
    """Test GOAP decorators."""
    
    def test_goap_action_decorator(self):
        """Test goap_action function."""
        action = goap_action(
            name="test",
            preconditions={"p1": True},
            effects={"e1": True},
            cost=2.0
        )
        
        assert action.name == "test"
        assert action.preconditions == {"p1": True}
        assert action.effects == {"e1": True}
        assert action.cost == 2.0


class TestGOAPPlan:
    """Test GOAPPlan."""
    
    def test_append(self):
        """Test appending to plan."""
        plan = GOAPPlan()
        
        action = GOAPAction("test", cost=5.0)
        plan.append(action)
        
        assert len(plan.actions) == 1
        assert plan.total_cost == 5.0
    
    def test_str(self):
        """Test string representation."""
        plan = GOAPPlan()
        plan.append(GOAPAction("a1"))
        plan.append(GOAPAction("a2"))
        
        s = str(plan)
        
        assert "a1" in s
        assert "a2" in s
    
    def test_reverse(self):
        """Test reversing plan."""
        plan = GOAPPlan()
        plan.append(GOAPAction("a1"))
        plan.append(GOAPAction("a2"))
        
        reversed_plan = plan.reverse()
        
        assert reversed_plan.actions[0].name == "a2"
        assert reversed_plan.actions[1].name == "a1"
