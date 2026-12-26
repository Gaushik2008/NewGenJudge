"""Structured argument protocol. Everything an agent says arrives as one of these shapes and is
then checked against the case record and the legal corpus before it is stored."""
from typing import Literal

from pydantic import BaseModel, Field

Side = Literal["A", "B"]
Basis = Literal["evidence", "law", "allegation", "inference"]
Uncertainty = Literal["low", "medium", "high"]
Ground = Literal["unsupported_fact", "contradictory_evidence", "missing_legal_element", "wrong_statutory_reading",
                 "inapplicable_precedent", "distinguishable_precedent", "alternative_explanation",
                 "procedural_objection"]
Outcome = Literal["accepted", "refuted", "partially_refuted", "conceded", "unresolved", "more_evidence_needed"]
FindingState = Literal["a_better_supported", "b_better_supported", "both_partially_supported",
                       "insufficient_evidence", "legal_uncertainty", "jurisdictional_uncertainty",
                       "settlement_may_be_appropriate", "legal_review_required", "outside_scope"]


class StatuteRef(BaseModel):
    act_key: str
    number: str


class JudgmentRef(BaseModel):
    key: str
    passage: str | None = Field(None, max_length=120, description="The passage id from the JUDGMENTS list that you rely on")
    scr_page: int | None = None
    paragraph: str | None = Field(None, max_length=12, description="Paragraph number exactly as printed, e.g. 12 or 3.6")
    quote: str | None = Field(None, max_length=600, description="Exact words from the judgment relied on")
    proposition: str | None = Field(None, max_length=400, description="The legal proposition this authority is cited for")


Category = Literal["factual_assertion", "statutory_proposition", "precedent_proposition", "legal_interpretation",
                   "argumentative_inference", "hypothetical_proposition", "procedural_assertion", "requested_remedy"]


class Point(BaseModel):
    issue_id: str
    claim: str = Field(max_length=700)
    basis: Basis
    category: Category = Field("factual_assertion", description="What kind of point this is; it decides how the point is checked")
    evidence_ids: list[int] = []
    opposing_evidence_ids: list[int] = []
    statutes: list[StatuteRef] = []
    judgments: list[JudgmentRef] = []
    reasoning: str = Field(max_length=1500, description="Short explanation tied to the cited material")
    weaknesses: list[str] = []
    uncertainty: Uncertainty = "medium"


class Issue(BaseModel):
    id: str = Field(pattern=r"^I\d+$")
    question: str = Field(max_length=300)
    elements: list[str] = []


class Issues(BaseModel):
    issues: list[Issue] = Field(min_length=1, max_length=6)


class Fact(BaseModel):
    statement: str = Field(max_length=400)
    evidence_ids: list[int] = []
    status: Literal["admitted", "disputed", "alleged_by_a", "alleged_by_b"]


class Facts(BaseModel):
    facts: list[Fact] = Field(max_length=25)
    contradictions: list[str] = []
    missing_evidence: list[str] = []


class Opening(BaseModel):
    position: str = Field(max_length=900)
    requested_resolution: str = Field(max_length=500)
    points: list[Point] = Field(min_length=1, max_length=6)
    known_weaknesses: list[str] = []
    adverse_authorities: list[JudgmentRef] = []


class Challenge(BaseModel):
    target_argument_id: str
    ground: Ground
    point: Point


class Challenges(BaseModel):
    challenges: list[Challenge] = Field(max_length=6)


class Rebuttal(BaseModel):
    challenge_id: str
    outcome: Outcome
    point: Point


class Rebuttals(BaseModel):
    rebuttals: list[Rebuttal] = Field(max_length=8)


class Question(BaseModel):
    to_side: Side
    issue_id: str
    question: str = Field(max_length=400)
    why: str = Field(max_length=300)


class Questions(BaseModel):
    questions: list[Question] = Field(max_length=6)


class Closing(BaseModel):
    summary: str = Field(max_length=1200)
    concessions: list[str] = []
    disputed_facts: list[str] = []
    requested_resolution: str = Field(max_length=500)
    uncertainty: Uncertainty = "medium"


class FactRef(BaseModel):
    """One fact relied on for an element. Who did it and whom it helps are separate fields on purpose."""
    evidence_id: int
    passage: str = Field(max_length=300, description="The exact words of the document that state the fact")
    actor: Literal["A", "B", "third_party", "unknown"] = Field("unknown", description="Who did or said the thing")
    subject: str = Field("", max_length=80)
    action: str = Field("", max_length=80)
    object: str = Field("", max_length=120)
    favours: Literal["A", "B", "neither"] = Field(description="Whose position on this issue the fact helps; not who is mentioned")


class Attribution(BaseModel):
    fact_id: str
    favours: Literal["A", "B", "neither"]


class Attributions(BaseModel):
    items: list[Attribution] = Field(max_length=60)


class FactReading(BaseModel):
    fact_id: str
    shows: Literal["true", "false", "neither"] = Field(description="Does the passage tend to show the element is true, false, or neither")


class ElementNeed(BaseModel):
    element_id: str
    needed_by: Literal["A", "B", "neither"] = Field(description="Which party needs this element to be true to succeed on the issue")


class ElementReadings(BaseModel):
    facts: list[FactReading] = Field(max_length=60)
    elements: list[ElementNeed] = Field(max_length=40)


class Element(BaseModel):
    element: str = Field(max_length=300, description="One thing that has to be shown for this issue")
    burden_on: Side
    status: Literal["established", "contested", "not_shown"]
    facts: list[FactRef] = Field([], max_length=6)
    evidence_for: list[int] = []      # filled in by the fact attribution guard from checked facts, not by the model
    evidence_against: list[int] = []


class Finding(BaseModel):
    issue_id: str
    # Required: a real model left the table out when it was optional, and the finding then rested on its label alone.
    elements: list[Element] = Field(min_length=1, max_length=8)
    state: FindingState
    reasoning: str = Field(max_length=1800)
    evidence_ids: list[int] = []
    argument_ids: list[str] = []
    statutes: list[StatuteRef] = []
    judgments: list[JudgmentRef] = []
    burden: str = Field("", max_length=400)
    unresolved: list[str] = []


class Assessment(BaseModel):
    findings: list[Finding] = Field(min_length=1, max_length=6)
    recommendation: str = Field(max_length=1500)
    settlement_may_help: bool = False


class StressItem(BaseModel):
    issue_id: str
    strongest_counter: str = Field(max_length=700)
    hidden_assumptions: list[str] = []
    verdict: Literal["holds", "weakened", "fails"]


class StressTest(BaseModel):
    items: list[StressItem] = Field(max_length=6)


class Review(BaseModel):
    outcome: Literal["maintained", "modified", "more_evidence_required", "full_reassessment_required",
                     "legal_review_required"]
    reasons: list[str] = []
    changed_findings: list[Finding] = []


class Repair(BaseModel):
    index: int
    evidence_ids: list[int] = []
    statutes: list[StatuteRef] = []
    judgments: list[JudgmentRef] = []
    unsupported: bool = Field(False, description="True when nothing in the record or the lists supports the point")


class Repairs(BaseModel):
    repairs: list[Repair] = Field(max_length=10)


class Expansion(BaseModel):
    issues: list[str] = Field(default=[], max_length=10)
    statutory_terms: list[str] = Field(default=[], max_length=15)
    likely_provisions: list[str] = Field(default=[], max_length=10)
