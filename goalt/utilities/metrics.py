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
from dataclasses import dataclass, field
from metrologic.measurements.measurements import Measurement

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "../evaluation/_data_", ".yaml")


@dataclass
class AntiGoalMeasurement(Measurement):
    """A measurement value for tracking goal progress."""

    name: str = None
    value: float = None
    unit: str = None
    timestamp: dt.datetime = field(default_factory=dt.datetime.now)
    metadata: dict = field(default_factory=dict)

    def __repr__(self) -> str:
        return f"Measurement({self.name}={self.value} {self.unit})"


@dataclass
class GoalMeasurement(Measurement):
    """A measurement value for tracking goal progress."""

    name: str = None
    value: float = None
    unit: str = None
    timestamp: dt.datetime = field(default_factory=dt.datetime.now)
    metadata: dict = field(default_factory=dict)

    def __repr__(self) -> str:
        return f"Measurement({self.name}={self.value} {self.unit})"


@dataclass
class RuleResult:
    """Result of evaluating a single rule."""

    rule: dict
    passed: bool
    message: str
    evaluated_at: dt.datetime = field(default_factory=dt.datetime.now)

    def to_dict(self) -> dict:
        return {
            "rule": self.rule,
            "passed": self.passed,
            "message": self.message,
            "evaluated_at": self.evaluated_at.isoformat(),
        }


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
