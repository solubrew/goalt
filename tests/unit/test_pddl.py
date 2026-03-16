"""
Test PDDL planning module.
"""

import pytest
from goalt.planning.pddl import (
    PDDLDomain,
    PDDLProblem,
    PDDLPlanner,
    PDDLType,
    PDDLPredicate,
    PDDLObject,
    parse_pddl_domain,
    generate_pddl_files
)
from goalt.planning.state import WorldState
from goalt.planning.domain import Domain, Action


class TestPDDLTypes:
    """Test PDDL type definitions."""
    
    def test_create_type(self):
        """Test creating a PDDL type."""
        ptype = PDDLType(name="robot")
        assert ptype.name == "robot"
        assert ptype.parent is None
    
    def test_type_with_parent(self):
        """Test type with parent."""
        ptype = PDDLType(name="humanoid", parent="robot")
        assert ptype.name == "humanoid"
        assert ptype.parent == "robot"


class TestPDDLPredicate:
    """Test PDDL predicate definitions."""
    
    def test_create_predicate(self):
        """Test creating a PDDL predicate."""
        pred = PDDLPredicate(name="at", parameters=[("robot", "object"), ("loc", "location")])
        assert pred.name == "at"
        assert len(pred.parameters) == 2
    
    def test_predicate_str(self):
        """Test predicate string representation."""
        pred = PDDLPredicate(name="at", parameters=[("robot", "object"), ("loc", "location")])
        pred_str = str(pred)
        
        assert "at" in pred_str
        assert "?robot" in pred_str


class TestPDDLDomain:
    """Test PDDL domain."""
    
    def test_create_domain(self):
        """Test creating a PDDL domain."""
        domain = PDDLDomain(name="test-domain")
        assert domain.name == "test-domain"
    
    def test_domain_to_pddl_string(self):
        """Test generating PDDL domain string."""
        domain = PDDLDomain(name="test")
        domain.requirements = [":strips"]
        
        pddl_str = domain.to_pddl_string()
        
        assert "test" in pddl_str
        assert "strips" in pddl_str
    
    def test_domain_from_internal(self):
        """Test converting internal domain to PDDL."""
        internal = Domain(name="robot")
        internal.add_action(Action(name="move"))
        
        pddl = PDDLDomain.from_domain(internal)
        
        assert pddl.name == "robot"
        assert len(pddl.actions) == 1


class TestPDDLProblem:
    """Test PDDL problem."""
    
    def test_create_problem(self):
        """Test creating a PDDL problem."""
        problem = PDDLProblem(name="test-problem", domain="test-domain")
        assert problem.name == "test-problem"
        assert problem.domain == "test-domain"
    
    def test_problem_to_pddl_string(self):
        """Test generating PDDL problem string."""
        problem = PDDLProblem(name="test", domain="test-domain")
        problem.init.set("at", {"robot": "loc1"})
        problem.goal.set("at", {"robot": "loc2"})
        
        pddl_str = problem.to_pddl_string()
        
        assert "test" in pddl_str
        assert "test-domain" in pddl_str
    
    def test_problem_from_states(self):
        """Test creating PDDL problem from states."""
        initial = WorldState()
        initial.set("at", {"robot": "loc1"})
        
        goal = WorldState()
        goal.set("at", {"robot": "loc2"})
        
        problem = PDDLProblem.from_states(
            name="test",
            domain_name="robot",
            initial_state=initial,
            goal_state=goal
        )
        
        assert problem.name == "test"
        assert problem.domain == "robot"


class TestPDDLPlanner:
    """Test PDDL planner."""
    
    def test_create_planner(self):
        """Test creating a PDDL planner."""
        domain = PDDLDomain(name="test")
        planner = PDDLPlanner(domain)
        
        assert planner is not None
    
    def test_plan_with_world_state(self):
        """Test planning with WorldState goal."""
        from goalt.planning.domain import Domain, Action, Literal, Predicate, Effect
        
        # Create domain
        domain = Domain(name="test")
        action = Action(
            name="achieve",
            preconditions=[],
            effects=[Effect("add", Predicate("done", ()))]
        )
        domain.add_action(action)
        
        planner = PDDLPlanner(domain)
        
        initial = WorldState()
        goal = WorldState()
        goal.set("done", {})
        
        plan = planner.plan(initial, goal)
        
        assert plan is not None


class TestPDDLHelpers:
    """Test PDDL helper functions."""
    
    def test_generate_pddl_files(self):
        """Test generating PDDL files."""
        domain = Domain(name="test")
        domain.add_action(Action(name="test_action"))
        
        initial = WorldState()
        initial.set("start", {})
        
        goal = WorldState()
        goal.set("goal", {})
        
        domain_file, problem_file = generate_pddl_files(
            domain, initial, goal,
            domain_file="test_domain.pddl",
            problem_file="test_problem.pddl"
        )
        
        assert "test" in domain_file
        assert "test" in problem_file
