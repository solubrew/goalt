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
        self.antigoals.append(antigoal)

    def add_boundaries(self, boundary):
        """"""
        if boundary is None:
            raise ValueError("Boundary cannot be None")
        self.boundaries.append(boundary)
        return self

    def add_goal(self, goal=None):
        """"""
        if goal is None:
            raise ValueError("Goal cannot be None")
        self.goals.append(goal)
        return self

    def add_rubric(self, rubric=None):
        """"""
        if rubric is None:
            raise ValueError("Rubric cannot be None")
        self.rubrics.append(rubric)
        return self


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
