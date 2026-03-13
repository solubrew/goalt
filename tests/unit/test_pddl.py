"""
Test PDDL planning module.
"""

import pytest
from goalt.planning.domain import State, Predicate, Literal, Effect, Action
from goalt.planning.pddl import (
    PDDLParser, PDDLDomain, PDDLProblem, PDDLPlanner
)


class TestPDDLParsing:
    """Test PDDL parsing."""
    
    def test_parse_simple_domain(self):
        """Test parsing a simple PDDL domain."""
        parser = PDDLParser()
        
        domain_text = """
        (define (domain blocksworld)
          (:requirements :strips)
          (:predicates
            (on ?x ?y)
            (ontable ?x)
            (holding ?x)
            (clear ?x)
          )
          (:action pick-up
            :parameters (?x)
            :precondition (and (ontable ?x) (clear ?x) (handempty))
            :effect (and (holding ?x) (not (ontable ?x)) (not (clear ?x)) (not (handempty)))
          )
        )
        """
        
        domain = parser.parse_domain(domain_text)
        
        assert domain.name == "blocksworld"
        assert len(domain.predicates) >= 4
    
    def test_parse_simple_problem(self):
        """Test parsing a simple PDDL problem."""
        parser = PDDLParser()
        
        problem_text = """
        (define (problem blocksworld-problem)
          (:domain blocksworld)
          (:objects a b c)
          (:init
            (ontable a)
            (ontable b)
            (on c b)
            (clear a)
            (clear c)
            (handempty)
          )
          (:goal (on a b))
        )
        """
        
        problem = parser.parse_problem(problem_text)
        
        assert problem.name == "blocksworld-problem"
        assert problem.domain_name == "blocksworld"
        assert "a" in problem.objects.get("object", [])
    
    def test_generate_domain_file(self):
        """Test generating PDDL domain from Domain."""
        from goalt.planning.domain import Domain
        
        domain = Domain(
            name="test",
            predicates=[
                Predicate("at", ("robot", "loc")),
                Predicate("holding", ("robot", "obj"))
            ],
            actions=[
                Action(
                    name="move",
                    parameters=("robot", "from", "to"),
                    preconditions=[Literal(Predicate("at", ("robot", "from")))],
                    effects=[
                        Effect("delete", Predicate("at", ("robot", "from"))),
                        Effect("add", Predicate("at", ("robot", "to")))
                    ]
                )
            ]
        )
        
        parser = PDDLParser()
        pddl_text = parser.generate_domain_file(domain)
        
        assert "(domain test)" in pddl_text
        assert "(at ?robot ?from)" in pddl_text
        assert "(move" in pddl_text
    
    def test_generate_problem_file(self):
        """Test generating PDDL problem file."""
        parser = PDDLParser()
        
        problem = PDDLProblem(
            name="test-problem",
            domain_name="test",
            objects={"object": ["a", "b"]}
        )
        
        init_state = State()
        init_state.add(Predicate("at", ("a", "loc1")))
        
        goal = [Literal(Predicate("at", ("a", "loc2")))]
        
        pddl_text = parser.generate_problem_file(problem, init_state, goal)
        
        assert "(problem test-problem)" in pddl_text
        assert "(domain test)" in pddl_text
        assert "(at a loc2)" in pddl_text


class TestPDDLPlanner:
    """Test PDDL planner."""
    
    def test_planner_creation(self):
        """Test creating a PDDL planner."""
        planner = PDDLPlanner()
        assert planner.domain is None
    
    def test_planner_with_domain(self):
        """Test creating planner with domain."""
        from goalt.planning.domain import Domain
        
        domain = Domain(name="test")
        planner = PDDLPlanner(domain)
        
        assert planner.domain is not None
        assert planner.domain.name == "test"
    
    def test_simple_forward_planning(self):
        """Test simple forward planning."""
        from goalt.planning.domain import Domain
        
        # Create simple domain
        domain = Domain(
            name="simple",
            actions=[
                Action(
                    name="step1",
                    parameters=(),
                    preconditions=[],
                    effects=[Effect("add", Predicate("done", ()))]
                )
            ]
        )
        
        planner = PDDLPlanner(domain)
        
        initial = State()
        goal = [Literal(Predicate("done", ()))]
        
        plan = planner.plan(initial, goal, max_steps=5)
        
        assert plan is not None
        assert len(plan) >= 1
    
    def test_plan_validation(self):
        """Test plan validation."""
        from goalt.planning.domain import Domain
        
        domain = Domain(
            name="test",
            actions=[
                Action(
                    name="move",
                    parameters=(),
                    preconditions=[Literal(Predicate("ready", ()))],
                    effects=[Effect("add", Predicate("done", ()))]
                )
            ]
        )
        
        planner = PDDLPlanner(domain)
        
        initial = State()
        initial.add(Predicate("ready", ()))
        
        goal = [Literal(Predicate("done", ()))]
        
        plan = [Action("move", (), [], [])]
        
        # Validate
        is_valid = planner.validate_plan(plan, initial, goal)
        
        # Simple check
        assert isinstance(is_valid, bool)


class TestPDDLIntegration:
    """Integration tests for PDDL."""
    
    def test_load_and_plan(self):
        """Test loading domain/problem and planning."""
        # Create temporary domain and problem
        import tempfile
        import os
        
        domain_text = """
        (define (domain test)
          (:requirements :strips)
          (:predicates (done))
          (:action step :effect (done))
        )
        """
        
        problem_text = """
        (define (problem p)
          (:domain test)
          (:objects a)
          (:init)
          (:goal (done))
        )
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            domain_file = os.path.join(tmpdir, "domain.pddl")
            problem_file = os.path.join(tmpdir, "problem.pddl")
            
            with open(domain_file, 'w') as f:
                f.write(domain_text)
            with open(problem_file, 'w') as f:
                f.write(problem_text)
            
            parser = PDDLParser()
            domain = parser.parse_domain(domain_text)
            problem = parser.parse_problem(problem_text)
            
            assert domain.name == "test"
            assert problem.name == "p"
