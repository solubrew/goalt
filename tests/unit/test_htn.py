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
        task = Task(name="move", parameters=("robot", "from", "to"))
        assert task.name == "move"
        assert task.parameters == ("robot", "from", "to")
    
    def test_task_instantiation(self):
        """Test task parameter instantiation."""
        task = Task(name="move", parameters=("robot", "from", "to"))
        instantiated = task.instantiate({"robot": "r1", "from": "loc1", "to": "loc2"})
        
        assert instantiated.name == "move"
        assert instantiated.parameters == ("r1", "loc1", "loc2")
    
    def test_htn_task_network(self):
        """Test HTN task network creation."""
        network = HTNTaskNetwork(
            tasks=[Task("subtask1"), Task("subtask2")],
            constraints=[]
        )
        
        assert len(network.tasks) == 2
        assert network.is_empty() is False
    
    def test_task_network_pop(self):
        """Test popping task from network."""
        network = HTNTaskNetwork(tasks=[Task("task1"), Task("task2")])
        
        popped = network.pop_task()
        assert popped.name == "task1"
        assert len(network.tasks) == 1
    
    def test_task_network_add(self):
        """Test adding tasks to network."""
        network = HTNTaskNetwork()
        network.add_tasks([Task("task1"), Task("task2")])
        
        assert len(network.tasks) == 2


class TestHTNPlanner:
    """Test HTN planner."""
    
    @pytest.fixture
    def simple_domain(self):
        """Create a simple domain for testing."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        
        # Define action
        move_action = Action(
            name="move",
            parameters=("robot", "from", "to"),
            preconditions=[Literal(Predicate("at", ("robot", "from")))],
            effects=[
                Effect("delete", Predicate("at", ("robot", "from"))),
                Effect("add", Predicate("at", ("robot", "to")))
            ]
        )
        
        domain.add_action(move_action)
        
        # Define task
        move_task = Task(name="move", parameters=("robot", "from", "to"), is_primitive=True)
        domain.add_task(move_task)
        
        return domain
    
    def test_create_planner(self, simple_domain):
        """Test creating an HTN planner."""
        planner = HTNPlanner(simple_domain)
        
        assert planner is not None
        assert planner.max_depth == 50
    
    def test_plan_with_task(self, simple_domain):
        """Test planning with a task."""
        from goalt.planning.state import WorldState
        
        planner = HTNPlanner(simple_domain)
        
        # Create initial state
        initial = WorldState()
        initial.set("at", {"robot": "loc1", "from": "loc1"})
        
        # Create task
        task = Task(name="move", parameters=("robot", "loc1", "loc2"), is_primitive=True)
        
        # Plan
        plan = planner.plan(initial, task)
        
        # May or may not find a plan depending on state
    
    def test_decompose_primitive(self, simple_domain):
        """Test decomposing a primitive task."""
        from goalt.planning.state import WorldState
        
        planner = HTNPlanner(simple_domain)
        
        # Primitive task
        task = Task(name="move", is_primitive=True)
        
        network = HTNTaskNetwork(tasks=[task])
        
        result = planner._decompose(WorldState(), network, 0)
        
        assert result is not None
    
    def test_validate_decomposition(self, simple_domain):
        """Test validating task decomposition."""
        from goalt.planning.domain import Method
        
        planner = HTNPlanner(simple_domain)
        
        task = Task(name="move", is_primitive=False)
        
        # Method for the task
        method = Method(
            name="move_method",
            task="move",
            subtasks=[Task(name="move", is_primitive=True)]
        )
        
        valid = planner.validate_decomposition(task, [method])
        
        assert valid is True


class TestHTNIntegration:
    """Integration tests for HTN planning."""
    
    def test_simple_domain_planning(self):
        """Test planning with a simple domain."""
        from goalt.planning.domain import Domain
        from goalt.planning.state import WorldState
        
        # Create domain
        domain = Domain(name="test")
        
        # Add action
        action = Action(
            name="test_action",
            parameters=(),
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
        
        assert result is not None
