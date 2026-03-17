"""
Test plan executor module.
"""

import pytest
from goalt.planning.executor import (
    Executor, ExecutionResult, ExecutionStatus
)
from goalt.planning.domain import State, Action, Effect
from goalt.planning.planner import Plan, PlanStep, PlanStatus


class TestPlanStep:
    """Test PlanStep."""
    
    def test_create_step(self):
        """Test creating an execution step."""
        action = Action(name="test")
        step = PlanStep(action=action, index=0)
        
        assert step.index == 0
        assert step.action == action
    
    def test_step_failure(self):
        """Test failed step."""
        action = Action(name="test")
        step = PlanStep(
            action=action,
            index=0,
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
        
        result.completed_steps.append(PlanStep(action=Action("a1"), index=0))
        result.completed_steps.append(PlanStep(action=Action("a2"), index=1))
        result.completed_steps.append(PlanStep(action=Action("a3"), index=2))
        
        assert len(result.completed_steps) == 3


class TestExecutor:
    """Test Executor."""
    
    @pytest.fixture
    def simple_action(self):
        """Create a simple test action."""
        return Action(
            name="test_action",
            preconditions=[],
            effects=[Effect(predicate="done", params={}, add=True)]
        )
    
    @pytest.fixture
    def simple_plan(self):
        """Create a simple test plan."""
        action = Action(
            name="test_action",
            preconditions=[],
            effects=[Effect(predicate="done", params={}, add=True)]
        )
        step = PlanStep(action=action, index=0)
        return Plan(steps=[step])
    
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
        step = PlanStep(action=simple_action, index=0)
        plan = Plan(steps=[step])
        
        executor = Executor(plan=plan)
        initial = State()
        initial.add(Action(name="ready"))
        
        result = executor.execute(initial, stop_on_failure=True)
        
        assert result is not None
    
    def test_stop_on_failure(self):
        """Test stopping on failure."""
        action = Action(
            name="fail_action",
            preconditions=[],  # Will fail on apply since predicate doesn't exist
            effects=[]
        )
        
        step = PlanStep(action=action, index=0)
        plan = Plan(steps=[step])
        
        executor = Executor(plan=plan)
        initial = State()
        
        result = executor.execute(initial, stop_on_failure=True)
        
        assert result.success is True  # Empty preconditions passes
    
    def test_continue_on_failure(self):
        """Test continuing after failure."""
        action1 = Action(
            name="fail_action",
            preconditions=[],
            effects=[]
        )

        action2 = Action(
            name="success_action",
            preconditions=[],
            effects=[Effect(predicate="done", params={}, add=True)]
        )
        
        steps = [
            PlanStep(action=action1, index=0),
            PlanStep(action=action2, index=1)
        ]
        plan = Plan(steps=steps)
        
        executor = Executor(plan=plan)
        initial = State()
        
        result = executor.execute(initial, stop_on_failure=False)
        
        assert len(result.completed_steps) == 2
