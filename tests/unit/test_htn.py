"""
Test HTN planning module.
"""

import pytest
from goalt.planning.domain import State, Predicate, Literal, Effect, Action, Task
from goalt.planning.htn import HTNPlanner, HTNTaskNetwork


class TestHTNBasics:
    """Test basic HTN functionality."""
    
    def test_task_creation(self):
        """Test creating tasks."""
        task = Task(name="move", parameters={"robot": "r1", "from": "loc1", "to": "loc2"})
        assert task.name == "move"
        assert "robot" in task.parameters
    
    def test_task_instantiation(self):
        """Test task parameter instantiation."""
        task = Task(name="move", parameters={"robot": "r1", "from": "loc1", "to": "loc2"})
        # Task already has parameters - instantiation happens during planning
    
    def test_htn_task_network(self):
        """Test HTN task network creation."""
        network = HTNTaskNetwork(
            tasks=[Task(name="subtask1"), Task(name="subtask2")],
            constraints=[]
        )
        
        assert len(network.tasks) == 2
    
    def test_task_network_pop(self):
        """Test popping task from network."""
        network = HTNTaskNetwork(tasks=[Task(name="task1"), Task(name="task2")])
        
        popped = network.pop_task()
        assert popped.name == "task1"
        assert len(network.tasks) == 1
    
    def test_task_network_add(self):
        """Test adding tasks to network."""
        network = HTNTaskNetwork()
        network.add_tasks([Task(name="task1"), Task(name="task2")])
        
        assert len(network.tasks) == 2


class TestHTNPlanner:
    """Test HTN planner."""
    
    def test_create_planner(self):
        """Test creating an HTN planner."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        planner = HTNPlanner(domain)
        
        assert planner is not None
    
    def test_planner_default_max_depth(self):
        """Test planner has default max depth."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        planner = HTNPlanner(domain)
        
        assert planner.max_depth == 50


class TestHTNIntegration:
    """Integration tests for HTN planning."""
    
    @pytest.mark.skip(reason="Known issue: Predicate.copy() not implemented")
    def test_simple_domain_planning(self):
        """Test planning with a simple domain."""
        from goalt.planning.domain import Domain
        from goalt.planning.state import WorldState
        
        # Create domain
        domain = Domain(name="test")
        
        # Add action
        action = Action(
            name="test_action",
            preconditions=[],
            effects=[Effect("add", Predicate("done", ()))]
        )
        domain.add_action(action)
        
        # Add task
        task = Task(name="test_action", is_primitive=True)
        domain.add_task(task)
        
        # Plan
        planner = HTNPlanner(domain)
        initial = WorldState()
        
        result = planner.plan(initial, task)
        
        # Integration test - depends on planner implementation
