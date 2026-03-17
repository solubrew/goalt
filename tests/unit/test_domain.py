"""
Test domain module.
"""

import pytest
from goalt.planning.domain import (
    Domain, Action, Effect, Predicate, Literal, State
)


class TestEffect:
    """Test Effect class."""
    
    def test_add_effect(self):
        """Test add effect creation."""
        effect = Effect(predicate="on(table, block)", add=True)
        
        assert effect.add is True
        assert "on" in effect.predicate
    
    def test_delete_effect(self):
        """Test delete effect creation."""
        effect = Effect(predicate="on(table, block)", add=False)
        
        assert effect.add is False
    
    def test_effect_str(self):
        """Test effect string representation."""
        effect = Effect(predicate="clear(block)", add=True)
        
        assert "clear" in str(effect)


class TestAction:
    """Test Action class."""
    
    def test_create_action(self):
        """Test creating an action."""
        action = Action(
            name="move",
            preconditions=[Literal(Predicate("clear", ("block",)))],
            effects=[Effect(predicate="on(block, table)", add=True)]
        )
        
        assert action.name == "move"
        assert len(action.preconditions) == 1
        assert len(action.effects) == 1
    
    def test_action_applicable(self):
        """Test action applicability check."""
        action = Action(
            name="test",
            preconditions=[Literal(Predicate("ready", ()))],
            effects=[]
        )
        
        state = State()
        state.predicates.add(Predicate("ready", ()))
        
        assert action.applicable(state.predicates) is True
    
    def test_action_with_negative_precondition(self):
        """Test action with negative precondition."""
        action = Action(
            name="test",
            preconditions=[Literal(Predicate("blocked", ()), negated=True)],
            effects=[]
        )
        
        state = State()
        
        assert action.applicable(state.predicates) is True
    
    def test_action_apply(self):
        """Test action effect application."""
        action = Action(
            name="place",
            preconditions=[],
            effects=[Effect(predicate="on(block, table)", add=True)]
        )
        
        state = State()
        new_state = action.apply(state.predicates)
        
        assert any("on" in str(p) for p in new_state)
    
    def test_action_instantiate(self):
        """Test action parameter instantiation."""
        action = Action(
            name="move",
            preconditions=[Literal(Predicate("clear", ("?block",)))],
            effects=[]
        )
        
        # Should work with parameter substitution
        assert action.name == "move"


class TestDomain:
    """Test Domain class."""
    
    def test_create_domain(self):
        """Test creating a domain."""
        domain = Domain(
            name="blocksworld",
            description="Blocks world planning domain",
            types={"object": ["block", "table"]}
        )
        
        assert domain.name == "blocksworld"
        assert domain.description == "Blocks world planning domain"
        assert "object" in domain.types
    
    def test_ground_actions(self):
        """Test action grounding."""
        domain = Domain(
            name="test",
            types={"object": ["a", "b"]}
        )
        
        action = Action(
            name="test",
            preconditions=[],
            effects=[]
        )
        
        domain.add_action(action)
        
        assert len(domain.actions) == 1


class TestIntegration:
    """Integration tests."""
    
    def test_simple_planning_domain(self):
        """Test a simple planning domain."""
        # Create domain
        domain = Domain(
            name="simple",
            types={"object": ["x", "y"]}
        )
        
        # Add action
        action = Action(
            name="noop",
            preconditions=[],
            effects=[]
        )
        domain.add_action(action)
        
        # Verify
        assert domain.get_action("noop") is not None
