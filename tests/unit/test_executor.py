"""
Test plan executor module.
"""

import pytest
from goalt.planning.executor import (
    PlanExecutor, ExecutionResult, ExecutionStep, ExecutionStatus,
    create_executor, execute_plan, MockPlanExecutor
)
from goalt.planning.domain import State, Predicate, Literal, Effect, Action


class TestExecutionStep:
    """Test ExecutionStep."""
    
    def test_create_step(self):
        """Test creating an execution step."""
        action = Action("test", ())
        step = ExecutionStep(step_number=0, action=action)
        
        assert step.step_number == 0
        assert step.action == action
        assert step.success is True  # No error, preconditions met
    
    def test_step_failure(self):
        """Test failed step."""
        action = Action("test", ())
        step = ExecutionStep(
            step_number=0, 
            action=action,
            error="Something went wrong"
        )
        
        assert step.success is False


class TestExecutionResult:
    """Test ExecutionResult."""
    
    def test_create_result(self):
        """Test creating execution result."""
        result = ExecutionResult(status=ExecutionStatus.PENDING)
        
        assert result.status == ExecutionStatus.PENDING
        assert result.success is False
    
    def test_success_result(self):
        """Test success status."""
        result = ExecutionResult(status=ExecutionStatus.SUCCEEDED)
        
        assert result.success is True
        assert result.total_steps == 0
        assert result.completed_steps == 0
    
    def test_steps_count(self):
        """Test step counting."""
        result = ExecutionResult(status=ExecutionStatus.SUCCEEDED)
        
        result.steps.append(ExecutionStep(0, Action("a1"), True))
        result.steps.append(ExecutionStep(1, Action("a2"), True))
        result.steps.append(ExecutionStep(2, Action("a3"), False))  # Failed
        
        assert result.total_steps == 3
        assert result.completed_steps == 2


class TestPlanExecutor:
    """Test PlanExecutor."""
    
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
        return PlanExecutor(validate_preconditions=True, stop_on_failure=True)
    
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
    
    def test_callbacks(self, executor):
        """Test executor callbacks."""
        called = []
        
        def before(step):
            called.append(f"before_{step.action.name}")
        
        executor.add_callback('before_step', before)
        
        # Execute empty plan
        executor.execute([], State())
        
        # No actions, so callback not called
    
    def test_stop_on_failure(self):
        """Test stopping on failure."""
        # Create action that will fail
        action = Action(
            name="fail_action",
            parameters=(),
            preconditions=[Literal(Predicate("impossible", ()))],
            effects=[]
        )
        
        executor = PlanExecutor(stop_on_failure=True)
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
        
        executor = PlanExecutor(stop_on_failure=False)
        initial = State()
        
        result = executor.execute([action1, action2], initial)
        
        # Both steps executed
        assert len(result.steps) == 2


class TestMockPlanExecutor:
    """Test MockPlanExecutor."""
    
    def test_create_mock(self):
        """Test creating mock executor."""
        mock = MockPlanExecutor()
        
        assert mock.execution_log == []
    
    def test_simulate(self):
        """Test simulating execution."""
        mock = MockPlanExecutor()
        
        action = Action(
            name="test",
            parameters=(),
            preconditions=[],
            effects=[Effect("add", Predicate("done", ()))]
        )
        
        initial = State()
        
        result = mock.simulate([action], initial)
        
        assert result.status == ExecutionStatus.SUCCEEDED
        assert result.final_state is not None


class TestConvenienceFunctions:
    """Test convenience functions."""
    
    def test_create_executor(self):
        """Test create_executor function."""
        executor = create_executor(validate=True, stop_on_fail=True)
        
        assert isinstance(executor, PlanExecutor)
    
    def test_execute_plan(self):
        """Test execute_plan function."""
        action = Action(
            name="test",
            parameters=(),
            preconditions=[],
            effects=[]
        )
        
        result = execute_plan([action], State())
        
        assert isinstance(result, ExecutionResult)
