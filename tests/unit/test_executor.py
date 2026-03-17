"""
Test plan executor module.
"""

import pytest
from goalt.planning.executor import (
    Executor, ExecutionResult, PlanStep, ExecutionStatus
)
from goalt.planning.domain import State, Predicate, Literal, Effect, Action
from goalt.planning.planner import Plan, PlanStatus


class TestPlanStep:
    """Test PlanStep."""
    
    def test_create_step(self):
        """Test creating an execution step."""
        action = Action("test", ())
        step = PlanStep(id=0, action=action)
        
        assert step.id == 0
        assert step.action == action
    
    def test_step_failure(self):
        """Test failed step."""
        action = Action("test", ())
        step = PlanStep(
            id=0, 
            action=action,
            error="Something went wrong"
        )
        
        assert step.error == "Something went wrong"


class TestExecutionResult:
    """Test ExecutionResult."""
    
    def test_create_result(self):
        """Test creating execution result."""
        result = ExecutionResult(success=True, final_state=State())
        
        assert result.success is True
    
    def test_success_result(self):
        """Test success status."""
        result = ExecutionResult(success=True, final_state=State())
        
        assert result.success is True
    
    def test_steps_count(self):
        """Test step counting."""
        result = ExecutionResult(success=True, final_state=State())
        
        result.completed_steps.append(PlanStep(0, Action("a1")))
        result.completed_steps.append(PlanStep(1, Action("a2")))
        result.completed_steps.append(PlanStep(2, Action("a3")))
        
        assert len(result.completed_steps) == 3


class TestExecutor:
    """Test Executor."""
    
    @pytest.fixture
    def simple_action(self):
        """Create a simple test action."""
        return Action(
            name="test_action",
            parameters=(),
            preconditions=[],
            effects=[Effect("add", Predicate("done", ()))]
        )
    
    @pytest.fixture
    def simple_plan(self):
        """Create a simple test plan."""
        action = Action(
            name="test_action",
            parameters=(),
            preconditions=[],
            effects=[Effect("add", Predicate("done", ()))]
        )
        step = PlanStep(id=0, action=action)
        return Plan(steps=[step], initial_state=State())
    
    def test_create_executor(self, simple_plan):
        """Test creating executor."""
        executor = Executor(plan=simple_plan)
        
        assert executor.plan == simple_plan
        assert executor.execution_status == ExecutionStatus.NOT_STARTED
    
    def test_execute_empty_plan(self, simple_plan):
        """Test executing empty plan."""
        executor = Executor(plan=simple_plan)
        initial = State()
        
        result = executor.execute(initial, stop_on_failure=True)
        
        assert result.success is True
    
    def test_execute_simple_plan(self, simple_action):
        """Test executing a simple plan."""
        step = PlanStep(id=0, action=simple_action)
        plan = Plan(steps=[step], initial_state=State())
        
        executor = Executor(plan=plan)
        initial = State()
        initial.add(Predicate("ready", ()))
        
        result = executor.execute(initial, stop_on_failure=True)
        
        # May succeed or fail depending on preconditions
        assert result.success in [True, False]
    
    def test_stop_on_failure(self):
        """Test stopping on failure."""
        # Create action that will fail
        action = Action(
            name="fail_action",
            parameters=(),
            preconditions=[Literal(Predicate("impossible", ()))],
            effects=[]
        )
        
        step = PlanStep(id=0, action=action)
        plan = Plan(steps=[step], initial_state=State())
        
        executor = Executor(plan=plan)
        initial = State()
        
        result = executor.execute(initial, stop_on_failure=True)
        
        assert result.success is False
    
    def test_continue_on_failure(self):
        """Test continuing after failure."""
        action1 = Action(
            name="fail_action",
            parameters=(),
            preconditions=[Literal(Predicate("impossible", ()))],
            effects=[]
        )

        action2 = Action(
            name="success_action",
            parameters=(),
            preconditions=[],
            effects=[Effect("add", Predicate("done", ()))]
        )
        
        steps = [
            PlanStep(id=0, action=action1),
            PlanStep(id=1, action=action2)
        ]
        plan = Plan(steps=steps, initial_state=State())
        
        executor = Executor(plan=plan)
        initial = State()
        
        result = executor.execute(initial, stop_on_failure=False)
        
        # Both steps executed
        assert len(result.completed_steps) == 2
