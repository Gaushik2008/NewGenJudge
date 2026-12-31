"""Structured agency / representative-capacity reasoning (NewGenJudge 5.0).

See :mod:`ngj.authority.engine`.
"""
from ngj.authority.engine import (
    AuthorityAssessment,
    AuthorityFacts,
    assess_authority,
    decide_authority,
    derive_facts,
    load_decision_table,
)

__all__ = [
    "AuthorityAssessment",
    "AuthorityFacts",
    "assess_authority",
    "decide_authority",
    "derive_facts",
    "load_decision_table",
]
