# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
        docid:
        name:
        description: >
        version: 0.0.0.0.0.0
        authority: filesystem
        security: seclvl2
        <(WT)>: -32
"""

# -*- coding: utf-8 -*
# ======================================Standard Library Modules======================================================||
from os.path import abspath, dirname, join
import datetime as dt

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.goals.goals import AntiGoal, Goal, ProcessBoundary
from goalt.rubrics.models import Rubric, ProcessRubric

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", "goalt.yaml")


class GoaLT(object):
    """"""

    def __init__(self, cfg=None):
        """"""
        self.config = kahndor.Instruct(pxcfg).select("GoaLT").override(cfg)
        self.goals = []
        self.antigoals = []
        self.boundaries = []
        self.rubrics = []

    def add_antigoal(self, antigoal=None):
        """"""
        if antigoal is None:
            raise ValueError("Antigoal cannot be None")
        if isinstance(antigoal, dict):
            antigoal = AntiGoal.from_dict(antigoal)
        self.antigoals.append(antigoal)

    def add_antigoals(self, antigoals=[]):
        """"""
        if antigoals is None:
            raise ValueError("Antigoals cannot be None")
        for antigoal in antigoals:
            self.antigoals.append(antigoal)
        return self

    def add_boundaries(self, boundaries):
        """"""
        if boundaries is None:
            raise ValueError("Boundaries cannot be None")
        for boundary in boundaries:
            self.add_boundary(boundary)
        return self

    def add_boundary(self, boundary):
        """"""
        if boundary is None:
            raise ValueError("Boundary cannot be None")
        if isinstance(boundary, dict):
            boundary = ProcessBoundary.from_dict(boundary)
        self.boundaries.append(boundary)
        return self

    def add_goal(self, goal=None):
        """"""
        if goal is None:
            raise ValueError("Goal cannot be None")
        if isinstance(goal, dict):
            goal = Goal.from_dict(goal)
        self.goals.append(goal)
        return self

    def add_goals(self, goals=[]):
        if goals is None:
            raise ValueError("Goals cannot be None")
        for goal in goals:
            self.goals.append(goal)
        return self

    def add_rubric(self, rubric=None):
        """"""
        if rubric is None:
            raise ValueError("Rubric cannot be None")
        if isinstance(rubric, dict):
            rubric = Rubric.from_dict(rubric)
        self.rubrics.append(rubric)
        return self

    def add_rubrics(self, rubrics):
        if rubrics is None:
            raise ValueError("Rubrics cannot be None")
        for rubric in rubrics:
            self.rubrics.append(rubric)
        return self


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
