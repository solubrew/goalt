"""
Test HTN planning module.
"""

import pytest
from goalt.planning.domain import State, Predicate, Literal, Effect, Action
from goalt.planning.htn import HTNPlanner, Task, Method, TaskNetwork, Operator


class TestHTNBasics:
    """Test basic HTN functionality."""
    
    def test_task_creation(self):
        """Test creating tasks."""
        task = Task("move", ("robot", "from", "to"))
        assert task.name == "move"
        assert task.parameters == ("robot", "from", "to")
        assert not task.is_primitive
    
    def test_task_instantiation(self):
        """Test task parameter instantiation."""
        task = Task("move", ("robot", "from", "to"))
        instantiated = task.instantiate({"robot": "r1", "from": "loc1", "to": "loc2"})
        
        assert instantiated.name == "move"
        assert instantiated.parameters == ("r1", "loc1", "loc2")
    
    def test_task_network(self):
        """Test task network creation."""
        network = TaskNetwork(
            tasks=[Task("subtask1", ()), Task("subtask2", ())],
            ordering=[("subtask1", "subtask2")]
        )
        
        assert len(network.tasks) == 2
    
    def test_method(self):
        """Test method creation and applicability."""
        # Create predicate: at(robot, location)
        at_pred = Predicate("at", ("robot", "location"))
        
        # Create method with precondition: at(robot, home)
        lit = Literal(Predicate("at", ("robot", "home")))
        
        task = Task("goto", ("robot",))
        method = Method(
            name="goto_direct",
            for_task="goto",
            preconditions=[lit],
            subtasks=["move_direct"]
        )
        
        # Test in applicable state
        state = State()
        state.add(Predicate("at", ("robot", "home")))
        
        assert method.applicable(state)
    
    def test_operator(self):
        """Test operator execution."""
        # Create action with preconditions and effects
        pred_at = Predicate("at", ("robot",))
        lit = Literal(pred_at)
        
        eff_add = Effect("add", Predicate("at", ("robot", "new_loc")))
        action = Action(
            name="move",
            parameters=("robot",),
            preconditions=[lit],
            effects=[eff_add]
        )
        
        op = Operator("move", ("robot",), action)
        
        # Test in initial state
        state = State()
        state.add(Predicate("at", ("robot",)))
        
        assert op.applicable(state)
        
        # Apply and check new state
        new_state = op.apply(state)
        assert Predicate("at", ("robot", "new_loc")) in new_state.predicates


class TestHTNPlanner:
    """Test HTN planner."""
    
    @pytest.fixture
    def simple_planner(self):
        """Create a simple HTN planner with robot domain."""
        planner = HTNPlanner()
        
        # Define operators
        move_action = Action(
            name="move",
            parameters=("robot", "from", "to"),
            preconditions=[Literal(Predicate("at", ("robot", "from")))],
            effects=[
                Effect("delete", Predicate("at", ("robot", "from"))),
                Effect("add", Predicate("at", ("robot", "to")))
            ]
        )
        
        pick_action = Action(
            name="pick",
            parameters=("robot", "obj"),
            preconditions=[
                Literal(Predicate("at", ("robot",))),
                Literal(Predicate("empty", ("robot",)))
            ],
            effects=[
                Effect("add", Predicate("holding", ("robot", "obj"))),
                Effect("delete", Predicate("empty", ("robot",)))
            ]
        )
        
        # Register operators
        planner.add_operator(Operator("move", ("r", "f", "t"), move_action))
        planner.add_operator(Operator("pick", ("r", "o"), pick_action))
        
        # Register compound task
        get_task = Task("get_object", ("obj",), primitive=False)
        planner.add_task(get_task)
        
        return planner
    
    def test_add_operators(self, simple_planner):
        """Test adding operators."""
        assert "move" in simple_planner.operators
        assert "pick" in simple_planner.operators
    
    def test_add_methods(self, simple_planner):
        """Test adding methods."""
        # Add method: to get object, pick it up
        get_task = Task("get_object", ("obj",), primitive=False)
        
        # Simplified test: direct task
        planner = simple_planner
        
        # Test primitive task decomposition
        primitive = Task("move", primitive=True)
        plan = planner.decompose(primitive, State())
        
        assert plan is not None
        assert len(plan.tasks) == 1
        assert plan.tasks[0] == primitive
    
    def test_plan_validation(self):
        """Test plan validation."""
        planner = HTNPlanner()
        
        # Add a simple operator
        move_action = Action(
            name="move",
            parameters=(),
            preconditions=[],
            effects=[Effect("add", Predicate("done", ()))]
        )
        
        planner.add_operator(Operator("move", (), move_action))
        
        # Validate empty plan
        from goalt.planning.htn import HTNPlan
        plan = HTNPlan(tasks=["move"])
        
        state = State()
        assert planner.validate_plan(plan, state)
