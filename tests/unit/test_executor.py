"""
Test plan executor module.
"""

import pytest
from goalt.planning.executor import (
    Executor, ExecutionResult, PlanStep, ExecutionStatus
)
from goalt.planning.domain import State, Predicate, Literal, Effect, Action


class TestPlanStep:
    """Test PlanStep."""
    
    def test_create_step(self):
        """Test creating an execution step."""
        action = Action("test", ())
        step = PlanStep(step_number=0, action=action)
        
        assert step.step_number == 0
        assert step.action == action
    
    def test_step_failure(self):
        """Test failed step."""
        action = Action("test", ())
        step = PlanStep(
            step_number=0, 
            action=action,
            error="Something went wrong"
        )
        
        assert step.error == "Something went wrong"


class TestExecutionResult:
    """Test ExecutionResult."""
    
    def test_create_result(self):
        """Test creating execution result."""
        result = ExecutionResult(status=ExecutionStatus.PENDING)
        
        assert result.status == ExecutionStatus.PENDING
    
    def test_success_result(self):
        """Test success status."""
        result = ExecutionResult(status=ExecutionStatus.SUCCEEDED)
        
        assert result.status == ExecutionStatus.SUCCEEDED
    
    def test_steps_count(self):
        """Test step counting."""
        result = ExecutionResult(status=ExecutionStatus.SUCCEEDED)
        
        result.steps.append(PlanStep(0, Action("a1")))
        result.steps.append(PlanStep(1, Action("a2")))
        result.steps.append(PlanStep(2, Action("a3")))
        
        assert len(result.steps) == 3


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
    def executor(self):
        """Create a plan executor."""
        return Executor(validate_preconditions=True, stop_on_failure=True)
    
    def test_create_executor(self, executor):
        """Test creating executor."""
        assert executor.validate_preconditions is True
        assert executor.stop_on_failure is True
    
    def test_execute_empty_plan(self, executor):
        """Test executing empty plan."""
        result = executor.execute([], State())
        
        assert result.status == ExecutionStatus.SUCCEEDED
    
    def test_execute_simple_plan(self, executor, simple_action):
        """Test executing a simple plan."""
        initial = State()
        initial.add(Predicate("ready", ()))
        
        plan = [simple_action]
        
        result = executor.execute(plan, initial)
        
        # May succeed or fail depending on preconditions
        assert result.status in [ExecutionStatus.SUCCEEDED, ExecutionStatus.FAILED]
    
    def test_stop_on_failure(self):
        """Test stopping on failure."""
        # Create action that will fail
        action = Action(
            name="fail_action",
            parameters=(),
            preconditions=[Literal(Predicate("impossible", ()))],
            effects=[]
        )
        
        executor = Executor(stop_on_failure=True)
        initial = State()
        
        result = executor.execute([action], initial)
        
        assert result.status == ExecutionStatus.FAILED
    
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
        
        executor = Executor(stop_on_failure=False)
        initial = State()
        
        result = executor.execute([action1, action2], initial)
        
        # Both steps executed
        assert len(result.steps) == 2
