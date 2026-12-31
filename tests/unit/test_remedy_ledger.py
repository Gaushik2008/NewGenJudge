"""Deterministic remedy engine: exact Decimal arithmetic, entitlement/establishment split,
set-off capping, multi-claim lines, extent reconciliation and property/boundary tests."""
import random
from decimal import Decimal

import pytest

from ngj.calculation_engine.ledger import (
    RemedyLedger,
    arithmetic_extent,
    check_extent,
    extract_money_facts,
)


def test_f16_setoff_exceeding_the_deposit_leaves_no_refund_and_a_whole_defence():
    led = RemedyLedger()
    led.refund_base("deposit", "60000")
    led.deduction("rent", "45000", permitted=True)
    led.deduction("repairs", "17000", permitted=True)
    r = led.compute_refund()
    assert r.refund_due == Decimal("0.00")
    assert r.deductions_allowed_total == Decimal("62000.00")
    assert r.excess_deductions == Decimal("2000.00")  # never awarded to the owner
    # the model's "part" label contradicts the arithmetic: the set-off covers the whole deposit
    chk = check_extent("D1", "part", "62000", "60000")
    assert chk.arithmetic_extent == "whole" and not chk.consistent
    assert check_extent("D1", "whole", "62000", "60000").consistent


def test_f03_two_consignments_one_rejected():
    led = RemedyLedger()
    led.claim("lot1", "accepted and unpaid", "200000", payable=True)
    led.claim("lot2", "validly rejected", "160000", payable=False, reason="clause 4 inspection")
    r = led.compute_debt()
    assert r.claimed_total == Decimal("360000.00")
    assert r.payable_claim_total == Decimal("200000.00")
    assert r.amount_due == Decimal("200000.00")


def test_partial_deduction_is_part_extent_and_leaves_the_balance():
    led = RemedyLedger()
    led.refund_base("deposit", "60000")
    led.deduction("rent", "30000", permitted=True)
    r = led.compute_refund()
    assert r.refund_due == Decimal("30000.00")
    assert arithmetic_extent(Decimal(30000), Decimal(60000)) == "part"


@pytest.mark.parametrize("deduction,expected_refund,extent", [
    ("0", "60000.00", "none"),
    ("59999", "1.00", "part"),
    ("60000", "0.00", "whole"),
    ("60001", "0.00", "whole"),
    ("999999", "0.00", "whole"),
])
def test_boundary_values(deduction, expected_refund, extent):
    led = RemedyLedger()
    led.refund_base("deposit", "60000")
    led.deduction("all", deduction, permitted=True)
    r = led.compute_refund()
    assert r.refund_due == Decimal(expected_refund)
    assert arithmetic_extent(Decimal(deduction), Decimal(60000)) == extent
    if Decimal(deduction) > Decimal(60000):
        assert r.excess_deductions == Decimal(deduction) - Decimal(60000)


def test_disputed_and_legally_undecided_deductions_are_excluded_from_the_certain_total():
    led = RemedyLedger()
    led.refund_base("deposit", "60000")
    led.deduction("admitted rent", "10000", status="established", permitted=True)
    led.deduction("disputed repairs", "20000", status="disputed", permitted=True)
    led.deduction("forfeiture", "5000", status="established", permitted=None)  # penalty question open
    r = led.compute_refund()
    assert r.deductions_allowed_total == Decimal("10000.00")
    assert r.refund_due == Decimal("50000.00")
    # but the alternatives are shown, not hidden
    names = {s.name: s.refund_due for s in r.scenarios}
    assert names["if all established deductions are allowed"] == Decimal("45000.00")
    assert names["if disputed deductions are also accepted"] == Decimal("25000.00")
    assert any("forfeiture" in q for q in r.legal_questions)


def test_payments_reduce_debt_and_overpayment_is_not_awarded_as_a_debt():
    led = RemedyLedger()
    led.claim("invoice", "work done", "30000", payable=True)
    led.payment("10000")
    r = led.compute_debt()
    assert r.amount_due == Decimal("20000.00")
    led2 = RemedyLedger()
    led2.claim("invoice", "work", "10000", payable=True)
    led2.payment("15000")
    r2 = led2.compute_debt()
    assert r2.amount_due == Decimal("0.00") and r2.refund_due == Decimal("5000.00")


def test_extent_label_cannot_contradict_arithmetic_without_a_flag():
    assert check_extent("D1", "whole", "10", "10").consistent
    assert not check_extent("D1", "part", "10", "10").consistent
    assert check_extent("D1", "none", "0", "10").consistent
    assert not check_extent("D1", "whole", "4", "10").consistent


def test_money_fact_extraction_classifies_the_f16_settlement():
    note = ("SETTLEMENT NOTE. Agreed: rent for July, August and September 2026, Rs 45,000, is unpaid. "
            "Repair Rs 17,000. Both amounts to be adjusted against deposit of Rs 60,000. "
            "Owner will not claim the excess of Rs 2,000.")
    facts = extract_money_facts(note, source="#2")
    by_head = {}
    for f in facts:
        by_head.setdefault(f.head, []).append(f.amount)
    assert Decimal(45000) in by_head["rent"]
    assert Decimal(17000) in by_head["repairs"]
    assert Decimal(60000) in by_head["deposit"]


# ---- property-based invariants with a fixed seed (no extra dependency) ----
def test_ledger_invariants_hold_over_random_integer_inputs():
    rng = random.Random(20261230)
    for _ in range(400):
        base = Decimal(rng.randint(0, 500000))
        payments = [Decimal(rng.randint(0, 50000)) for _ in range(rng.randint(0, 4))]
        deductions = [(Decimal(rng.randint(0, 80000)), rng.choice(["established", "disputed"]),
                       rng.choice([True, False, None])) for _ in range(rng.randint(0, 5))]
        led = RemedyLedger()
        led.refund_base("deposit", base)
        for p in payments:
            led.payment(p)
        for i, (amt, status, permitted) in enumerate(deductions):
            led.deduction(f"h{i}", amt, status=status, permitted=permitted)
        r = led.compute_refund()
        allowed = sum((a for a, s, perm in deductions if s == "established" and perm is True), Decimal(0))
        paid = sum(payments, Decimal(0))
        expected = max(base - paid - allowed, Decimal("0.00"))
        assert r.refund_due == expected
        assert r.refund_due >= 0
        assert r.excess_deductions == max(Decimal("0.00"), paid + allowed - base) if base - paid - allowed < 0 else r.excess_deductions == 0
        # commutativity: a second ledger with deductions in reverse order gives the same refund
        led2 = RemedyLedger()
        led2.refund_base("deposit", base)
        for p in reversed(payments):
            led2.payment(p)
        for i, (amt, status, permitted) in reversed(list(enumerate(deductions))):
            led2.deduction(f"h{i}", amt, status=status, permitted=permitted)
        assert led2.compute_refund().refund_due == r.refund_due


def test_arithmetic_uses_exact_decimal_not_binary_float():
    led = RemedyLedger()
    led.refund_base("deposit", "0.10")
    led.deduction("x", "0.03", permitted=True)
    led.deduction("y", "0.03", permitted=True)
    r = led.compute_refund()
    assert r.refund_due == Decimal("0.04")  # 0.10 - 0.06 exactly
