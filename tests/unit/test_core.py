"""
Unit tests for goalt core module.
"""

import pytest
from datetime import datetime
from goalt.core import Goal, GoalDefinition, Measurement, GoalStatus


class TestMeasurement:
    """Tests for Measurement class."""

    def test_create_measurement(self):
        """Test creating a measurement."""
        m = Measurement(name="distance", value=10.0, unit="km")
        assert m.name == "distance"
        assert m.value == 10.0
        assert m.unit == "km"
        assert m.timestamp is not None

    def test_measurement_repr(self):
        """Test measurement string representation."""
        m = Measurement(name="distance", value=5.0, unit="km")
        assert "distance" in repr(m)
        assert "5.0" in repr(m)


class TestGoalDefinition:
    """Tests for GoalDefinition class."""

    def test_create_goal_definition(self):
        """Test creating a goal definition."""
        definition = GoalDefinition(
            name="Run Marathon",
            description="Complete a marathon",
            target_value=42.195,
            unit="km"
        )
        assert definition.name == "Run Marathon"
        assert definition.target_value == 42.195
        assert len(definition.measurements) == 0

    def test_add_measurement(self):
        """Test adding a measurement."""
        definition = GoalDefinition(
            name="Test",
            description="Test goal",
            target_value=100.0,
            unit="km"
        )
        m = Measurement(name="distance", value=50.0, unit="km")
        definition.add_measurement(m)
        
        assert len(definition.measurements) == 1
        assert definition.get_latest_value() == 50.0

    def test_get_progress_empty(self):
        """Test progress with no measurements."""
        definition = GoalDefinition(
            name="Test",
            description="Test",
            target_value=100.0,
            unit="km"
        )
        assert definition.get_progress() == 0.0

    def test_get_progress_with_measurements(self):
        """Test progress calculation."""
        definition = GoalDefinition(
            name="Test",
            description="Test",
            target_value=100.0,
            unit="km"
        )
        definition.add_measurement(Measurement(name="distance", value=25.0, unit="km"))
        
        assert definition.get_progress() == 25.0

    def test_get_progress_capped_at_100(self):
        """Test progress doesn't exceed 100%."""
        definition = GoalDefinition(
            name="Test",
            description="Test",
            target_value=50.0,
            unit="km"
        )
        definition.add_measurement(Measurement(name="distance", value=100.0, unit="km"))
        
        assert definition.get_progress() == 100.0


class TestGoal:
    """Tests for Goal class."""

    def test_create_goal(self):
        """Test creating a goal."""
        definition = GoalDefinition(
            name="Test",
            description="Test",
            target_value=100.0,
            unit="km"
        )
        goal = Goal(definition=definition)
        
        assert goal.status == GoalStatus.DRAFT
        assert goal.achieved_at is None

    def test_activate(self):
        """Test activating a goal."""
        definition = GoalDefinition(name="Test", description="Test", target_value=100.0, unit="km")
        goal = Goal(definition=definition)
        goal.activate()
        
        assert goal.status == GoalStatus.ACTIVE

    def test_achieve(self):
        """Test achieving a goal."""
        definition = GoalDefinition(name="Test", description="Test", target_value=100.0, unit="km")
        goal = Goal(definition=definition)
        goal.achieve()
        
        assert goal.status == GoalStatus.ACHIEVED
        assert goal.achieved_at is not None

    def test_fail(self):
        """Test failing a goal."""
        definition = GoalDefinition(name="Test", description="Test", target_value=100.0, unit="km")
        goal = Goal(definition=definition)
        goal.fail()
        
        assert goal.status == GoalStatus.FAILED

    def test_abandon(self):
        """Test abandoning a goal."""
        definition = GoalDefinition(name="Test", description="Test", target_value=100.0, unit="km")
        goal = Goal(definition=definition)
        goal.abandon()
        
        assert goal.status == GoalStatus.ABANDONED

    def test_progress_property(self):
        """Test progress property."""
        definition = GoalDefinition(name="Test", description="Test", target_value=100.0, unit="km")
        definition.add_measurement(Measurement(name="distance", value=50.0, unit="km"))
        goal = Goal(definition=definition)
        
        assert goal.progress == 50.0

    def test_is_complete_achieved(self):
        """Test is_complete for achieved goal."""
        definition = GoalDefinition(name="Test", description="Test", target_value=100.0, unit="km")
        goal = Goal(definition=definition)
        goal.achieve()
        
        assert goal.is_complete is True

    def test_is_complete_failed(self):
        """Test is_complete for failed goal."""
        definition = GoalDefinition(name="Test", description="Test", target_value=100.0, unit="km")
        goal = Goal(definition=definition)
        goal.fail()
        
        assert goal.is_complete is True

    def test_is_complete_active(self):
        """Test is_complete for active goal."""
        definition = GoalDefinition(name="Test", description="Test", target_value=100.0, unit="km")
        goal = Goal(definition=definition)
        goal.activate()
        
        assert goal.is_complete is False
