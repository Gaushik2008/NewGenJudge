"""Deterministic remedy / money ledger (NewGenJudge 5.0).

The brief's rule: *separate legal entitlement, factual establishment and arithmetic*, and
never ask a model to calculate what deterministic code can.

Three layers are kept apart here:

1. **Legal entitlement** — whether a head may be counted at all (a contractual deduction,
   an agreed damages cap, interest).  This is supplied by the caller from the rule and the
   established conditions; the ledger never invents permission.  ``permitted=None`` means
   the legal question is open and the head is excluded from the certain total but shown in
   an alternative scenario.
2. **Factual establishment** — whether the amount is admitted/established or disputed/alleged.
   Only ``established`` amounts enter the certain arithmetic.
3. **Arithmetic** — exact :class:`decimal.Decimal` addition, subtraction, capping and
   comparison, with the formula and every input retained.

The ledger also reconciles a model's ``extent`` labels (whole/part/none) against the
verified arithmetic, so a set-off that in fact covers the whole deposit cannot be reported
as "part" (the F16 failure), and an excess is never awarded.
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Literal

from pydantic import BaseModel, Field

PAISE = Decimal("0.01")
NOTE = "Arithmetic on the stated, established inputs only; legal permission and factual proof are separate; not an award."

Status = Literal["established", "disputed", "alleged"]
Extent = Literal["whole", "part", "none"]

_AMOUNT_RE = re.compile(r"(?:Rs\.?|INR|₹)\s*([0-9][0-9,]*(?:\.\d{1,2})?)", re.IGNORECASE)
_SENT_SPLIT = re.compile(r"(?<=[.!?。])\s+|\n+")

# head classification cues (order matters: more specific first)
_HEAD_CUES = [
    ("deposit", ("security deposit", "deposit of rs", "deposit rs", "the deposit", "deposit")),
    ("guarantee", ("guarantee", "surety")),
    ("advance", ("advance", "booking amount", "booking")),
    ("rent", ("rent for", "rent arrears", "arrears of rent", "month's rent", "months' rent", "rent of rs", "rent rs", "rent")),
    ("repairs", ("repair", "repairs", "damage", "damages", "broken", "wardrobe", "counter")),
    ("rejection", ("rejected", "rejection", "shade variation")),
    ("refund", ("refund", "return of", "money back")),
    ("interest", ("interest",)),
    ("damages", ("liquidated", "penalty", "agreed damages", "compensation")),
    ("payment", ("paid", "payment", "received", "in cash", "settled")),
    ("price", ("invoice", "price", "billed", "total rs", "value", "cost", "amount of rs", "sum of rs", "due")),
    ("deduction", ("deduct", "set off", "set-off", "adjust", "adjusted against")),
]


def D(value: Any) -> Decimal:
    return Decimal(str(value).replace(",", "")).quantize(PAISE, rounding=ROUND_HALF_UP)


# --------------------------------------------------------------------------- extraction
class MoneyFact(BaseModel):
    amount: Decimal
    head: str = "other"
    label: str = ""
    sentence: str = ""
    source: str = ""
    status: Status = "established"
    permitted: bool | None = None
    date: str = ""

    def as_item(self) -> MoneyItem:
        return MoneyItem(head=self.head, label=self.label or self.head, amount=self.amount, status=self.status,
                         permitted=self.permitted, source=self.source, quote=self.sentence)


def classify_head(sentence: str) -> str:
    low = sentence.lower()
    for head, cues in _HEAD_CUES:
        if any(c in low for c in cues):
            return head
    return "other"


def extract_money_facts(text: str, *, source: str = "", status: Status = "established",
                        permitted: bool | None = None, date: str = "") -> list[MoneyFact]:
    """Every rupee amount with the sentence it sits in and a classified head.

    The classification is a label for a human/rule to confirm, not a legal conclusion.
    """
    out: list[MoneyFact] = []
    for m in _AMOUNT_RE.finditer(text):
        try:
            amount = D(m.group(1))
        except (InvalidOperation, ValueError):
            continue
        # the sentence containing the match
        sent = text
        for s in _SENT_SPLIT.split(text):
            if m.group(0) in s:
                sent = " ".join(s.split())
                break
        head = classify_head(sent)
        label = sent[:120]
        out.append(MoneyFact(amount=amount, head=head, label=label, sentence=sent[:400], source=source,
                             status=status, permitted=permitted, date=date))
    return out


# --------------------------------------------------------------------------- ledger items
class MoneyItem(BaseModel):
    head: str
    label: str = ""
    amount: Decimal
    status: Status = "established"
    permitted: bool | None = None
    source: str = ""
    quote: str = ""
    line_id: str = ""
    note: str = ""


class ClaimLine(BaseModel):
    line_id: str
    label: str
    amount: Decimal
    status: Status = "established"
    payable: bool | None = None
    reason: str = ""
    source: str = ""
    quote: str = ""


class ExtentCheck(BaseModel):
    condition_id: str
    model_extent: str
    arithmetic_extent: Extent
    consistent: bool
    covered_amount: Decimal
    total_amount: Decimal
    ratio: str
    note: str = ""


class Scenario(BaseModel):
    name: str
    refund_due: Decimal = Decimal("0.00")
    amount_due: Decimal = Decimal("0.00")
    included: list[str] = Field(default_factory=list)
    note: str = ""


class RemedyResult(BaseModel):
    currency: str = "INR"
    mode: str = "refund"
    claimed_total: Decimal = Decimal("0.00")
    established_claim_total: Decimal = Decimal("0.00")
    payable_claim_total: Decimal = Decimal("0.00")
    refund_base: Decimal = Decimal("0.00")
    payments_total: Decimal = Decimal("0.00")
    deductions_claimed_total: Decimal = Decimal("0.00")
    deductions_established_total: Decimal = Decimal("0.00")
    deductions_allowed_total: Decimal = Decimal("0.00")
    refund_due: Decimal = Decimal("0.00")
    amount_due: Decimal = Decimal("0.00")
    excess_deductions: Decimal = Decimal("0.00")
    claim_lines: list[ClaimLine] = Field(default_factory=list)
    items: list[MoneyItem] = Field(default_factory=list)
    extent_checks: list[ExtentCheck] = Field(default_factory=list)
    scenarios: list[Scenario] = Field(default_factory=list)
    formula: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    legal_questions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    note: str = NOTE

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


def arithmetic_extent(covered: Decimal, total: Decimal) -> Extent:
    covered, total = D(covered), D(total)
    if total <= 0 or covered <= 0:
        return "none"
    if covered >= total:
        return "whole"
    return "part"


def check_extent(condition_id: str, model_extent: str, covered: Decimal, total: Decimal,
                 *, note: str = "") -> ExtentCheck:
    covered, total = D(covered), D(total)
    expected = arithmetic_extent(covered, total)
    model = (model_extent or "none").lower()
    if model not in ("whole", "part", "none"):
        model = "none"
    ratio = "0" if total <= 0 else str((covered / total).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
    consistent = model == expected
    return ExtentCheck(condition_id=condition_id, model_extent=model, arithmetic_extent=expected,
                       consistent=consistent, covered_amount=covered, total_amount=total, ratio=ratio,
                       note=note or ("" if consistent else f"model said {model}; arithmetic gives {expected}"))


class RemedyLedger:
    """Fluent builder.  Add facts, then :meth:`compute_refund` or :meth:`compute_debt`."""

    def __init__(self, currency: str = "INR"):
        self.currency = currency
        self.claims: list[ClaimLine] = []
        self.refund_bases: list[MoneyItem] = []   # deposits / advances the claimant paid and seeks back
        self.payments: list[MoneyItem] = []        # sums the respondent already paid/returned
        self.deductions: list[MoneyItem] = []      # sums the respondent may keep/set off
        self.extra: list[MoneyItem] = []

    # -- claim heads ------------------------------------------------------
    def claim(self, line_id: str, label: str, amount: Any, *, status: Status = "established",
              payable: bool | None = None, reason: str = "", source: str = "", quote: str = "") -> RemedyLedger:
        self.claims.append(ClaimLine(line_id=line_id, label=label, amount=D(amount), status=status,
                                     payable=payable, reason=reason, source=source, quote=quote))
        return self

    def refund_base(self, head: str, amount: Any, *, status: Status = "established", source: str = "",
                    quote: str = "", label: str = "") -> RemedyLedger:
        self.refund_bases.append(MoneyItem(head=head, label=label or head, amount=D(amount), status=status,
                                           source=source, quote=quote))
        return self

    def payment(self, amount: Any, *, status: Status = "established", source: str = "", quote: str = "",
                label: str = "payment", line_id: str = "") -> RemedyLedger:
        self.payments.append(MoneyItem(head="payment", label=label, amount=D(amount), status=status,
                                       source=source, quote=quote, line_id=line_id))
        return self

    def deduction(self, head: str, amount: Any, *, status: Status = "established", permitted: bool | None = True,
                  source: str = "", quote: str = "", label: str = "", line_id: str = "") -> RemedyLedger:
        self.deductions.append(MoneyItem(head=head, label=label or head, amount=D(amount), status=status,
                                        permitted=permitted, source=source, quote=quote, line_id=line_id))
        return self

    def item(self, item: MoneyItem) -> RemedyLedger:
        if item.head in ("deposit", "advance"):
            self.refund_bases.append(item)
        elif item.head == "payment":
            self.payments.append(item)
        elif item.head in ("rent", "repairs", "damages", "deduction", "interest"):
            self.deductions.append(item)
        else:
            self.extra.append(item)
        return self

    # -- totals -----------------------------------------------------------
    @staticmethod
    def _sum(items: list[MoneyItem], *, only_established: bool = True, only_allowed: bool = False) -> Decimal:
        total = Decimal("0.00")
        for it in items:
            if only_established and it.status != "established":
                continue
            if only_allowed and it.permitted is not True:
                continue
            total += it.amount
        return D(total)

    def _claim_totals(self) -> tuple[Decimal, Decimal, Decimal]:
        claimed = sum((c.amount for c in self.claims), Decimal("0.00"))
        established = sum((c.amount for c in self.claims if c.status == "established"), Decimal("0.00"))
        payable = sum((c.amount for c in self.claims if c.status == "established" and c.payable is not False), Decimal("0.00"))
        return D(claimed), D(established), D(payable)

    # -- refund (deposit / advance) --------------------------------------
    def compute_refund(self) -> RemedyResult:
        claimed, est_claims, payable_claims = self._claim_totals()
        base = self._sum(self.refund_bases)
        payments = self._sum(self.payments)
        ded_claimed = self._sum(self.deductions, only_established=False)
        ded_est = self._sum(self.deductions)
        ded_allowed = self._sum(self.deductions, only_allowed=True)
        # a deduction counts against the certain refund only when established AND legally permitted
        certain_ded = self._sum([d for d in self.deductions if d.status == "established" and d.permitted is True])
        refund = base - payments - certain_ded
        excess = D(-refund) if refund < 0 else Decimal("0.00")
        refund = max(refund, Decimal("0.00"))

        formula = [
            f"refund base (deposits/advances established) = {base}",
            f"payments/returns already made = {payments}",
            f"deductions claimed = {ded_claimed}; established = {ded_est}; established and permitted = {ded_allowed}",
            f"refund = {base} − {payments} − {certain_ded} = {base - payments - certain_ded}",
            f"refund reported (floored at 0) = {refund}" + (f"; deductions exceed the base by {excess}, not awarded" if excess else ""),
        ]
        assumptions = ["Each deduction is taken at its proved figure; whether the agreement permits it is a separate legal question."]
        legal_q = [f"{d.head}: legal permission to deduct is undecided" for d in self.deductions
                   if d.status == "established" and d.permitted is None]
        warnings = []
        if excess > 0:
            warnings.append(f"Established permitted deductions ({certain_ded}) exceed the refund base ({base}); the excess {excess} is not awarded and any waiver is respected.")
        if any(d.status == "disputed" for d in self.deductions):
            warnings.append("Disputed deductions are excluded from the certain refund and shown only in a scenario.")

        scenarios = self._refund_scenarios(base, payments)
        return RemedyResult(mode="refund", claimed_total=claimed, established_claim_total=est_claims,
                            payable_claim_total=payable_claims, refund_base=base, payments_total=payments,
                            deductions_claimed_total=ded_claimed, deductions_established_total=ded_est,
                            deductions_allowed_total=ded_allowed, refund_due=refund, amount_due=refund,
                            excess_deductions=excess, claim_lines=list(self.claims),
                            items=[*self.refund_bases, *self.payments, *self.deductions, *self.extra],
                            scenarios=scenarios, formula=formula, assumptions=assumptions,
                            legal_questions=legal_q, warnings=warnings)

    def _refund_scenarios(self, base: Decimal, payments: Decimal) -> list[Scenario]:
        out: list[Scenario] = []
        # certain: established + permitted
        certain = self._sum([d for d in self.deductions if d.status == "established" and d.permitted is True])
        out.append(Scenario(name="certain (established and permitted)", refund_due=max(base - payments - certain, Decimal("0.00")),
                            included=[d.head for d in self.deductions if d.status == "established" and d.permitted is True]))
        # if every established deduction were allowed
        est = self._sum(self.deductions)
        out.append(Scenario(name="if all established deductions are allowed",
                            refund_due=max(base - payments - est, Decimal("0.00")),
                            included=[d.head for d in self.deductions if d.status == "established"]))
        # if disputed deductions also accepted
        allc = self._sum(self.deductions, only_established=False)
        out.append(Scenario(name="if disputed deductions are also accepted",
                            refund_due=max(base - payments - allc, Decimal("0.00")),
                            included=[d.head for d in self.deductions]))
        return out

    # -- debt / price -----------------------------------------------------
    def compute_debt(self) -> RemedyResult:
        claimed, est_claims, payable = self._claim_totals()
        payments = self._sum(self.payments)
        ded_claimed = self._sum(self.deductions, only_established=False)
        ded_est = self._sum(self.deductions)
        ded_allowed = self._sum(self.deductions, only_allowed=True)
        certain_ded = self._sum([d for d in self.deductions if d.status == "established" and d.permitted is True])
        due = payable - payments - certain_ded
        overpaid = D(-due) if due < 0 else Decimal("0.00")
        due = max(due, Decimal("0.00"))
        formula = [
            f"claims: total {claimed}, established {est_claims}, payable (not defeated) {payable}",
            f"payments = {payments}; permitted established deductions/set-offs = {certain_ded}",
            f"amount due = {payable} − {payments} − {certain_ded} = {payable - payments - certain_ded}",
        ]
        if overpaid:
            formula.append(f"the credits exceed the payable claims by {overpaid}; reported as a possible refund, not an award to the respondent")
        scenarios = [
            Scenario(name="certain (payable claims, established payments and permitted set-offs)", amount_due=due,
                     included=[c.line_id for c in self.claims if c.payable is not False]),
            Scenario(name="if disputed claims are also accepted",
                     amount_due=max(est_claims - payments - certain_ded, Decimal("0.00"))),
        ]
        return RemedyResult(mode="debt", claimed_total=claimed, established_claim_total=est_claims,
                            payable_claim_total=payable, payments_total=payments,
                            deductions_claimed_total=ded_claimed, deductions_established_total=ded_est,
                            deductions_allowed_total=ded_allowed, amount_due=due, refund_due=overpaid,
                            excess_deductions=overpaid, claim_lines=list(self.claims),
                            items=[*self.payments, *self.deductions, *self.extra], scenarios=scenarios,
                            formula=formula,
                            assumptions=["A rejected claim line is excluded only when the rejection condition is established by the record."],
                            legal_questions=[f"{d.head}: permission to set off undecided" for d in self.deductions
                                             if d.status == "established" and d.permitted is None])

    # -- extent reconciliation --------------------------------------------
    def reconcile_extents(self, extents: dict[str, str], mapping: dict[str, tuple[Any, Any]]) -> list[ExtentCheck]:
        """For condition id -> (covered amount, total amount), check model extent labels."""
        checks = []
        for cid, (covered, total) in mapping.items():
            checks.append(check_extent(cid, extents.get(cid, "none"), covered, total))
        return checks
