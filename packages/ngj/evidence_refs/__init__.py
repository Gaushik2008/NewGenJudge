"""Deterministic evidence reference resolution (NewGenJudge 5.0).

Stable identifiers for the supplied record and the rules for checking a model's
reference against it. See :mod:`ngj.evidence_refs.resolver`.
"""
from ngj.evidence_refs.resolver import (
    Match,
    Reference,
    ReferenceResolution,
    ReferenceResolver,
    SourceDoc,
    Span,
    build_record,
)

__all__ = [
    "Match",
    "Reference",
    "ReferenceResolution",
    "ReferenceResolver",
    "SourceDoc",
    "Span",
    "build_record",
]
