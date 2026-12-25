from datetime import date
from decimal import Decimal

import pytest

from ngj.calculation_engine import money as calc


def test_outstanding_principal():
    c = calc.outstanding(Decimal(50000), [Decimal(20000), Decimal("5000.50")], [3, 4])
    assert c.result == "24999.50" and c.evidence_ids == [3, 4]
    assert "50000.00 − 25000.50" in c.steps[1]


def test_overpayment_is_reported_not_hidden():
    c = calc.outstanding(Decimal(1000), [Decimal(1200)])
    assert c.result == "0.00" and "exceed the agreed amount by 200.00" in c.assumptions[-1]


def test_simple_interest_exact():
    # 30,000 at 18% for 365 days is exactly 5,400.00; for 73 days exactly one fifth of that.
    assert calc.simple_interest(Decimal(30000), Decimal(18), date(2025, 1, 1), date(2026, 1, 1)).result == "5400.00"
    assert calc.simple_interest(Decimal(30000), Decimal(18), date(2025, 1, 1), date(2025, 3, 15)).result == "1080.00"


def test_simple_interest_rounds_half_up_to_paise():
    # 100 × 10% × 1 ÷ 365 = 0.02739… → 0.03
    assert calc.simple_interest(Decimal(100), Decimal(10), date(2025, 1, 1), date(2025, 1, 2)).result == "0.03"


def test_no_float_drift():
    # 0.1 + 0.2 style inputs stay exact
    assert calc.outstanding(Decimal("0.30"), [Decimal("0.10"), Decimal("0.20")]).result == "0.00"


def test_compound_interest_monthly():
    # 12 completed months at 12% a year compounded monthly: 100000 × 1.01^12 − 100000 = 12682.50
    c = calc.compound_interest(Decimal(100000), Decimal(12), date(2025, 1, 1), date(2026, 1, 1), 12)
    assert c.result == "12682.50" and c.inputs["completed_periods"] == 12


def test_deposit_refund():
    c = calc.deposit_refund(Decimal(60000), {"painting": Decimal(8000), "unpaid rent": Decimal(15000)})
    assert c.result == "37000.00"


@pytest.mark.parametrize("call", [
    lambda: calc.simple_interest(Decimal(-1), Decimal(5), date(2025, 1, 1), date(2025, 2, 1)),
    lambda: calc.simple_interest(Decimal(1), Decimal(5), date(2025, 2, 1), date(2025, 1, 1)),
    lambda: calc.outstanding(Decimal(10), [Decimal(-5)]),
])
def test_invalid_inputs_are_refused(call):
    with pytest.raises(ValueError):
        call()


def test_every_result_disclaims_prediction():
    assert "not a prediction" in calc.settlement_options(Decimal(30000)).note
