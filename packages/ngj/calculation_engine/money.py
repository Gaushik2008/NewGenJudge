"""Authoritative money arithmetic: Decimal only, every result carries its formula and inputs.

A result says what the arithmetic gives on the stated inputs. It never says what a court
would award.
"""
from dataclasses import asdict, dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

PAISE = Decimal("0.01")
NOTE = "Arithmetic on the stated inputs only; not a prediction of what any court or forum would award."


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(PAISE, rounding=ROUND_HALF_UP)


@dataclass
class Calculation:
    name: str
    formula: str
    inputs: dict
    result: str
    steps: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    evidence_ids: list[int] = field(default_factory=list)
    basis: str = ""
    note: str = NOTE

    def dict(self) -> dict:
        return asdict(self)


def _days(start: date, end: date) -> int:
    if end < start:
        raise ValueError("end date is before start date")
    return (end - start).days


def outstanding(agreed: Decimal, payments: list[Decimal], evidence_ids: list[int] | None = None) -> Calculation:
    agreed, payments = money(agreed), [money(p) for p in payments]
    if agreed < 0 or any(p < 0 for p in payments):
        raise ValueError("amounts cannot be negative")
    paid = sum(payments, Decimal("0.00"))
    balance = agreed - paid
    c = Calculation("Outstanding principal", "agreed amount − sum of verified payments",
                    {"agreed": str(agreed), "payments": [str(p) for p in payments]}, str(max(balance, Decimal("0.00"))),
                    [f"paid = {' + '.join(map(str, payments)) or '0.00'} = {paid}", f"balance = {agreed} − {paid} = {balance}"],
                    ["Only the payments listed are counted."], evidence_ids or [])
    if balance < 0:
        c.assumptions.append(f"Payments exceed the agreed amount by {-balance}; outstanding is shown as 0.00.")
    return c


def simple_interest(principal: Decimal, annual_rate_percent: Decimal, start: date, end: date,
                    basis: str = "", evidence_ids: list[int] | None = None) -> Calculation:
    p, r, days = money(principal), Decimal(str(annual_rate_percent)), _days(start, end)
    if p < 0 or r < 0:
        raise ValueError("principal and rate cannot be negative")
    interest = money(p * r / Decimal(100) * Decimal(days) / Decimal(365))
    return Calculation("Simple interest", "principal × rate% × days ÷ 365",
                       {"principal": str(p), "annual_rate_percent": str(r), "from": start.isoformat(),
                        "to": end.isoformat(), "days": days}, str(interest),
                       [f"{p} × {r}% × {days} ÷ 365 = {interest}", f"principal + interest = {p + interest}"],
                       ["A 365-day year is used.", "The rate is taken as given; whether it is recoverable is a legal question."],
                       evidence_ids or [], basis)


def compound_interest(principal: Decimal, annual_rate_percent: Decimal, start: date, end: date,
                      periods_per_year: int = 12, basis: str = "", evidence_ids: list[int] | None = None) -> Calculation:
    p, r, days = money(principal), Decimal(str(annual_rate_percent)), _days(start, end)
    if p < 0 or r < 0 or periods_per_year < 1:
        raise ValueError("invalid inputs")
    whole = days * periods_per_year // 365  # completed compounding periods only
    amount = p
    for _ in range(whole):
        amount = amount * (1 + r / Decimal(100) / periods_per_year)
    interest = money(amount - p)
    return Calculation("Compound interest", "principal × (1 + rate% ÷ n)^(completed periods) − principal",
                       {"principal": str(p), "annual_rate_percent": str(r), "from": start.isoformat(),
                        "to": end.isoformat(), "periods_per_year": periods_per_year, "completed_periods": whole},
                       str(interest), [f"{p} compounded over {whole} period(s) = {money(amount)}"],
                       ["Only completed periods are compounded; the part-period at the end earns nothing.",
                        "Compound interest is recoverable only where a contract or law allows it."],
                       evidence_ids or [], basis)


def deposit_refund(deposit: Decimal, deductions: dict[str, Decimal], evidence_ids: list[int] | None = None) -> Calculation:
    d = money(deposit)
    items = {k: money(v) for k, v in deductions.items()}
    if d < 0 or any(v < 0 for v in items.values()):
        raise ValueError("amounts cannot be negative")
    total = sum(items.values(), Decimal("0.00"))
    refund = d - total
    c = Calculation("Security deposit refund", "deposit − sum of deductions",
                    {"deposit": str(d), "deductions": {k: str(v) for k, v in items.items()}},
                    str(max(refund, Decimal("0.00"))),
                    [f"deductions = {total}", f"refund = {d} − {total} = {refund}"],
                    ["Each deduction is taken at the figure claimed; whether it is justified is a separate question."],
                    evidence_ids or [])
    if refund < 0:
        c.assumptions.append(f"Deductions exceed the deposit by {-refund}; refund is shown as 0.00.")
    return c


def settlement_options(amount: Decimal, percentages=(100, 75, 50), instalments=(1, 3, 6)) -> Calculation:
    a = money(amount)
    table = {f"{pc}% in {n} instalment(s)": str(money(a * pc / 100 / n)) + " each"
             for pc in percentages for n in instalments}
    return Calculation("Illustrative settlement schedules", "amount × percentage ÷ instalments",
                       {"amount": str(a)}, str(a), [f"{k}: {v}" for k, v in table.items()],
                       ["Illustrations for discussion only. Neither party is asked to accept any of them."])
