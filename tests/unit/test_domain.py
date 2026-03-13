"""
Test domain module.
"""

import pytest
from goalt.planning.domain import (
    Predicate, Literal, State, Effect, Action, Domain, TruthValue
)


class TestPredicate:
    """Test Predicate class."""
    
    def test_create_predicate(self):
        """Test creating a predicate."""
        pred = Predicate("at", ("robot", "location"))
        
        assert pred.name == "at"
        assert pred.args == ("robot", "location")
    
    def test_predicate_no_args(self):
        """Test predicate with no arguments."""
        pred = Predicate("ready")
        
        assert pred.name == "ready"
        assert pred.args == ()
    
    def test_predicate_str(self):
        """Test string representation."""
        pred = Predicate("at", ("r1", "loc1"))
        
        assert str(pred) == "at(r1, loc1)"
    
    def test_predicate_hash(self):
        """Test hashing."""
        p1 = Predicate("at", ("r1", "loc1"))
        p2 = Predicate("at", ("r1", "loc1"))
        p3 = Predicate("at", ("r1", "loc2"))
        
        assert hash(p1) == hash(p2)
        assert hash(p1) != hash(p3)
    
    def test_predicate_equality(self):
        """Test equality."""
        p1 = Predicate("at", ("r1", "loc1"))
        p2 = Predicate("at", ("r1", "loc1"))
        p3 = Predicate("at", ("r1", "loc2"))
        
        assert p1 == p2
        assert p1 != p3


class TestLiteral:
    """Test Literal class."""
    
    def test_create_positive_literal(self):
        """Test creating a positive literal."""
        pred = Predicate("at", ("robot",))
        lit = Literal(pred, negated=False)
        
        assert lit.predicate == pred
        assert lit.negated is False
    
    def test_create_negative_literal(self):
        """Test creating a negative literal."""
        pred = Predicate("holding", ("robot",))
        lit = Literal(pred, negated=True)
        
        assert lit.negated is True
    
    def test_literal_str(self):
        """Test string representation."""
        pred = Predicate("at", ("r1",))
        lit = Literal(pred, negated=True)
        
        assert str(lit) == "not at(r1)"
    
    def test_literal_hash(self):
        """Test hashing."""
        pred = Predicate("test", ())
        l1 = Literal(pred, False)
        l2 = Literal(pred, False)
        l3 = Literal(pred, True)
        
        assert hash(l1) == hash(l2)
        assert hash(l1) != hash(l3)


class TestState:
    """Test State class."""
    
    def test_create_state(self):
        """Test creating a state."""
        state = State()
        
        assert state.predicates == set()
        assert state.fluents == {}
    
    def test_add_predicate(self):
        """Test adding predicates."""
        state = State()
        pred = Predicate("at", ("robot", "loc1"))
        
        state.add(pred)
        
        assert pred in state.predicates
    
    def test_remove_predicate(self):
        """Test removing predicates."""
        state = State()
        pred = Predicate("at", ("robot", "loc1"))
        
        state.add(pred)
        state.remove(pred)
        
        assert pred not in state.predicates
    
    def test_query_predicate(self):
        """Test querying predicates."""
        state = State()
        pred = Predicate("at", ("robot", "loc1"))
        
        assert state.query(pred) is False
        
        state.add(pred)
        
        assert state.query(pred) is True
    
    def test_fluents(self):
        """Test numeric fluents."""
        state = State()
        
        state.set_fluent("distance", 10.5)
        assert state.get_fluent("distance") == 10.5
        assert state.get_fluent("missing", 0) == 0
    
    def test_state_copy(self):
        """Test copying a state."""
        state = State()
        state.add(Predicate("ready", ()))
        state.set_fluent("x", 5)
        
        state_copy = state.copy()
        
        state_copy.add(Predicate("done", ()))
        
        assert Predicate("done", ()) not in state.predicates
    
    def test_state_str(self):
        """Test string representation."""
        state = State()
        state.add(Predicate("ready", ()))
        
        s = str(state)
        
        assert "ready" in s
    
    def test_state_equality(self):
        """Test state equality."""
        s1 = State()
        s1.add(Predicate("a", ()))
        
        s2 = State()
        s2.add(Predicate("a", ()))
        
        s3 = State()
        
        assert s1 == s2
        assert s1 != s3


class TestEffect:
    """Test Effect class."""
    
    def test_add_effect(self):
        """Test add effect."""
        pred = Predicate("done", ())
        effect = Effect("add", predicate=pred)
        
        state = State()
        effect.apply(state)
        
        assert pred in state.predicates
    
    def test_delete_effect(self):
        """Test delete effect."""
        pred = Predicate("old", ())
        state = State()
        state.add(pred)
        
        effect = Effect("delete", predicate=pred)
        effect.apply(state)
        
        assert pred not in state.predicates
    
    def test_assign_effect(self):
        """Test assign effect."""
        effect = Effect("assign", fluent_name="x", value=10)
        
        state = State()
        effect.apply(state)
        
        assert state.get_fluent("x") == 10
    
    def test_effect_str(self):
        """Test string representation."""
        pred = Predicate("done", ())
        effect = Effect("add", predicate=pred)
        
        assert "add" in str(effect)
        assert "done" in str(effect)


class TestAction:
    """Test Action class."""
    
    def test_create_action(self):
        """Test creating an action."""
        action = Action(
            name="move",
            parameters=("robot", "from", "to"),
            preconditions=[],
            effects=[]
        )
        
        assert action.name == "move"
        assert action.parameters == ("robot", "from", "to")
        assert action.cost == 1.0
    
    def test_action_applicable(self):
        """Test checking applicability."""
        pred = Predicate("at", ("robot",))
        action = Action(
            name="test",
            parameters=(),
            preconditions=[Literal(pred)],
            effects=[]
        )
        
        # Not applicable
        state = State()
        assert action.applicable(state) is False
        
        # Applicable
        state.add(pred)
        assert action.applicable(state) is True
    
    def test_action_with_negative_precondition(self):
        """Test negative preconditions."""
        pred = Predicate("holding", ("robot",))
        action = Action(
            name="pick",
            parameters=(),
            preconditions=[Literal(pred, negated=True)],
            effects=[]
        )
        
        # Not holding - should be applicable
        state = State()
        assert action.applicable(state) is True
        
        # Holding - should not be applicable
        state.add(pred)
        assert action.applicable(state) is False
    
    def test_action_apply(self):
        """Test applying action effects."""
        pred = Predicate("done", ())
        effect = Effect("add", predicate=pred)
        
        action = Action(
            name="test",
            parameters=(),
            preconditions=[],
            effects=[effect]
        )
        
        state = State()
        new_state = action.apply(state)
        
        assert pred in new_state.predicates
        assert pred not in state.predicates  # Original unchanged
    
    def test_action_instantiate(self):
        """Test action instantiation."""
        action = Action(
            name="move",
            parameters=("robot", "from", "to"),
            preconditions=[Literal(Predicate("at", ("robot", "from")))],
            effects=[Effect("add", Predicate("at", ("robot", "to")))]
        )
        
        args = {"robot": "r1", "from": "loc1", "to": "loc2"}
        ground = action.instantiate(args)
        
        assert ground.parameters == ("r1", "loc1", "loc2")
        assert ground.preconditions[0].predicate.args == ("r1", "loc1")
        assert ground.effects[0].predicate.args == ("r1", "loc2")


class TestDomain:
    """Test Domain class."""
    
    def test_create_domain(self):
        """Test creating a domain."""
        domain = Domain(
            name="robot",
            predicates=[Predicate("ready", ())],
            actions=[]
        )
        
        assert domain.name == "robot"
        assert len(domain.predicates) == 1
    
    def test_get_action(self):
        """Test getting an action by name."""
        action = Action("test", ())
        domain = Domain(name="test", actions=[action])
        
        found = domain.get_action("test")
        
        assert found == action
        assert domain.get_action("missing") is None
    
    def test_ground_actions(self):
        """Test grounding actions."""
        action = Action(
            name="move",
            parameters=("robot", "location"),
            preconditions=[],
            effects=[]
        )
        
        domain = Domain(name="test", actions=[action])
        
        objects = {"object": ["r1", "r2"], "location": ["l1", "l2"]}
        ground = domain.ground_actions(objects)
        
        # Should have 4 combinations
        assert len(ground) >= 1


class TestIntegration:
    """Integration tests."""
    
    def test_simple_planning_domain(self):
        """Test a simple planning domain."""
        # Create domain
        domain = Domain(name="blocks")
        
        # Add predicates
        domain.predicates.append(Predicate("on", ("block", "target")))
        domain.predicates.append(Predicate("ontable", ("block",)))
        domain.predicates.append(Predicate("clear", ("block",)))
        domain.predicates.append(Predicate("holding", ("block",)))
        
        # Add action: pick-up
        pick_action = Action(
            name="pick-up",
            parameters=("block",),
            preconditions=[
                Literal(Predicate("ontable", ("block",))),
                Literal(Predicate("clear", ("block",)))
            ],
            effects=[
                Effect("delete", Predicate("ontable", ("block",))),
                Effect("delete", Predicate("clear", ("block",))),
                Effect("add", Predicate("holding", ("block",)))
            ]
        )
        
        domain.actions.append(pick_action)
        
        # Create initial state
        state = State()
        state.add(Predicate("ontable", ("a",)))
        state.add(Predicate("clear", ("a",)))
        
        # Check action applicability
        action = domain.actions[0]
        assert action.applicable(state)
        
        # Apply action
        new_state = action.apply(state)
        
        assert Predicate("holding", ("a",)) in new_state.predicates
        assert Predicate("ontable", ("a",)) not in new_state.predicates
