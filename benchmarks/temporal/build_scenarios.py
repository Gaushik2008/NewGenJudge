"""Builds the frozen temporal regression set (scenarios.jsonl). Expected values are worked out
here from the date each scenario was built from, never by calling the engine under test.

    uv run python benchmarks/temporal/build_scenarios.py
"""
import json
from datetime import date
from pathlib import Path

MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
out = []


def add(kind, **kw):
    out.append({"id": f"T{len(out) + 1:03d}", "kind": kind, **kw})


DATES = [date(2026, 1, 20), date(2026, 3, 2), date(2026, 3, 15), date(2025, 12, 31), date(2024, 2, 29), date(2026, 5, 5),
         date(1947, 11, 23), date(2026, 10, 1), date(2023, 7, 13), date(2026, 4, 3), date(2019, 8, 9), date(2026, 12, 25)]
for d in DATES:
    amb = d.day <= 12 and d.day != d.month
    alt = date(d.year, d.day, d.month).isoformat() if amb else None
    for sep in "/-.":
        for pad in (True, False):
            raw = (f"{d.day:02d}{sep}{d.month:02d}{sep}{d.year}" if pad else f"{d.day}{sep}{d.month}{sep}{d.year}")
            add("parse", text=f"The invoice was raised on {raw} for the work.", raw=raw, value=d.isoformat(),
                ambiguous=amb, alternative=alt)
    add("parse", text=f"Recorded {d.isoformat()} in the ledger.", raw=d.isoformat(), value=d.isoformat(), ambiguous=False, alternative=None)
    for raw in (f"{d.day} {MON[d.month - 1]} {d.year}", f"{d.day}th {MON[d.month - 1][:3]}, {d.year}",
                f"{MON[d.month - 1]} {d.day}, {d.year}", f"{d.day}-{MON[d.month - 1][:3]}-{d.year}"):
        add("parse", text=f"Signed and delivered: {raw}.", raw=raw, value=d.isoformat(), ambiguous=False, alternative=None)

# The document's own convention settles an otherwise ambiguous date.
for amb_raw, dmy, mdy in [("03/04/2026", "2026-04-03", "2026-03-04"), ("05/06/2025", "2025-06-05", "2025-05-06"),
                          ("01/02/2026", "2026-02-01", "2026-01-02"), ("11/12/2024", "2024-12-11", "2024-11-12"),
                          ("07/08/2026", "2026-08-07", "2026-07-08"), ("02/10/2026", "2026-10-02", "2026-02-10")]:
    add("convention", text=f"Agreement dated 25/01/2026. Payment due {amb_raw}.", raw=amb_raw, value=dmy, ambiguous=False)
    add("convention", text=f"Agreement dated 01/25/2026. Payment due {amb_raw}.", raw=amb_raw, value=mdy, ambiguous=False)
    add("convention", text=f"Agreement dated 25/01/2026 and again 01/25/2026. Payment due {amb_raw}.", raw=amb_raw, value=None,
        ambiguous=True, problem="conflicting_conventions")
    add("convention", text=f"Payment due {amb_raw}.", raw=amb_raw, value=dmy, ambiguous=True, problem="ambiguous_day_month")

for raw in ("31/02/2025", "30-02-2024", "31/04/2026", "29/02/2025", "32/01/2026", "00/05/2026", "15/13/2026", "2026-02-30", "31 June 2026"):
    add("invalid", text=f"The notice is dated {raw}.", raw=raw)
for raw in ("5/6/26", "01-03-26", "25/12/99", "1.1.47"):
    add("two_digit_year", text=f"Delivered on {raw} as agreed.", raw=raw)
for text in ("Call 044-2345-6789 for details.", "Invoice no. 12/345/67890.", "Section 12.3.1 applies.", "Rs. 1,20,000 was paid.",
             "Version 10.2.2026.1 of the software.", "Ratio 3/4 of the fee.", "Clause 7.2 and clause 11."):
    add("no_date", text=text)

for text, role in [
    ("Payment due by 15 March 2026.", "due"), ("The amount is payable on or before 30/04/2026.", "due"),
    ("AGREEMENT dated 05/01/2026 between the parties.", "execution"), ("This deed was executed on 13 July 2023.", "execution"),
    ("Advance of Rs. 20,000 received on 2026-01-10.", "payment"), ("Rs 8,500 was deposited on 4 March 1947.", "payment"),
    ("The goods were delivered on 20/05/2026.", "delivery"), ("The tenant vacated on 31 August 2026.", "delivery"),
    ("Legal notice sent on 18/06/2026.", "notice"), ("By email of 2 March 2026 the client wrote.", "notice"),
    ("The contract was rescinded on 23 November 1947.", "breach"), ("The machine stopped working on 10 June 2026.", "breach"),
    ("Deadline: 31/12/2026.", "due"), ("Signed on 14/02/2026 at Chennai.", "execution"), ("Transferred 03 August 2026 by NEFT.", "payment"),
    ("The site went live 01 March 2026.", "delivery"), ("He refused on 22/09/2026.", "breach"), ("She complained on 19/07/2026.", "notice")]:
    add("role", text=text, role=role)

RECORD = ["Message from Client to Developer on 20/01/2026: Don't forget coupons.", "From: Client. Date: 02/03/2026. The site is live.",
          "INVOICE No. 17 dated 01/03/2026. Due date: 15/03/2026. Advance received on 05/01/2026."]
add("scrub", record=RECORD, removed=["20/03/2026"], observed_failure=True,
    text="Whether Party A delivered a working site, considering the client's request for a coupon feature made on 20/03/2026?")
for text, removed in [
    ("The client asked for coupons on 20/01/2026.", []), ("The client asked for coupons on 20 January 2026.", []),
    ("The client asked for coupons on 2026-01-20 and confirmed on 2 March 2026.", []),
    ("The invoice fell due on 15/03/2026.", []), ("The invoice fell due on 15/04/2026.", ["15/04/2026"]),
    ("The advance was received on 05/01/2026 and the balance on 05/02/2026.", ["05/02/2026"]),
    ("Delivery took place on 1 March 2026.", []), ("Delivery took place on 1 March 2025.", ["1 March 2025"]),
    ("The email of 03/02/2026 confirms it.", []),  # 02/03 is ambiguous in the record; both readings are known
    ("Party B wrote on 21/01/2026.", ["21/01/2026"]), ("Nothing happened before 2026-01-05.", []),
    ("The notice of 31/12/2026 was ignored.", ["31/12/2026"]), ("There are no dates here.", []),
    ("On 20/01/2026, 02/03/2026 and 15/03/2026 the parties wrote.", []),
    ("On 20/01/2026, 02/03/2026 and 16/03/2026 the parties wrote.", ["16/03/2026"]),
    ("Due on March 15, 2026 under the invoice.", []), ("Due on March 16, 2026 under the invoice.", ["March 16, 2026"]),
    ("The contract of 5th Jan, 2026 governs.", []), ("The contract of 6th Jan, 2026 governs.", ["6th Jan, 2026"]),
    ("Payment was made on 15-03-2026.", []), ("Payment was made on 15.03.2027.", ["15.03.2027"])]:
    add("scrub", record=RECORD, text=text, removed=removed)

for cause, yrs, mos, days, today, last, status in [
    ("2025-01-10", 2, 0, 0, "2026-12-25", "2027-01-10", "within_time"), ("2025-01-10", 2, 0, 0, "2027-01-10", "2027-01-10", "within_time"),
    ("2025-01-10", 2, 0, 0, "2027-01-11", "2027-01-10", "out_of_time_unless_delay_condoned"),
    ("2024-02-29", 2, 0, 0, "2026-02-28", "2026-02-28", "within_time"), ("2024-02-29", 2, 0, 0, "2026-03-01", "2026-02-28", "out_of_time_unless_delay_condoned"),
    ("2024-02-29", 4, 0, 0, "2028-02-29", "2028-02-29", "within_time"), ("2023-03-15", 3, 0, 0, "2026-03-15", "2026-03-15", "within_time"),
    ("2023-03-15", 3, 0, 0, "2026-03-16", "2026-03-15", "out_of_time_unless_delay_condoned"),
    ("2026-01-31", 0, 1, 0, "2026-02-28", "2026-02-28", "within_time"), ("2026-01-31", 0, 1, 0, "2026-03-01", "2026-02-28", "out_of_time_unless_delay_condoned"),
    ("2026-08-31", 0, 6, 0, "2027-02-28", "2027-02-28", "within_time"), ("2026-03-01", 0, 0, 30, "2026-03-31", "2026-03-31", "within_time"),
    ("2026-03-01", 0, 0, 30, "2026-04-01", "2026-03-31", "out_of_time_unless_delay_condoned"),
    ("2026-06-10", 2, 0, 0, "2026-12-25", "2028-06-10", "within_time"), ("1947-11-23", 3, 0, 0, "1950-11-23", "1950-11-23", "within_time"),
    ("2025-12-31", 1, 0, 0, "2026-12-31", "2026-12-31", "within_time"), ("2025-12-31", 1, 0, 1, "2027-01-01", "2027-01-01", "within_time"),
    ("2026-11-30", 0, 3, 0, "2027-03-01", "2027-02-28", "out_of_time_unless_delay_condoned")]:
    add("limitation", cause=cause, years=yrs, months=mos, days=days, today=today, last_day=last, status=status)
add("limitation_future", cause="2027-01-01", years=2, today="2026-12-25")

for decided, as_of, ok in [("1969-08-19", "1969-08-19", False), ("1969-08-18", "1969-08-19", True), ("1963-01-15", "1969-08-19", True),
                           ("2015-01-09", "1969-08-19", False), ("2020-12-14", "2020-12-15", True), ("2025-04-29", "2025-04-28", False)]:
    add("eligibility", decided=decided, as_of=as_of, eligible=ok)

for act, on, status in [("bsa-2023", "2024-06-30", "not_commenced"), ("bsa-2023", "2024-07-01", "in_force"), ("bsa-2023", "2023-12-25", "not_commenced"),
                        ("contract-act-1872", "1872-08-31", "not_commenced"), ("contract-act-1872", "1872-09-01", "in_force"),
                        ("contract-act-1872", "2026-01-01", "in_force"), ("consumer-protection-act-2019", "2020-07-23", "commencement_unverified"),
                        ("consumer-protection-act-2019", "2026-01-01", "commencement_unverified"), ("mediation-act-2023", "2023-10-08", "not_commenced"),
                        ("mediation-act-2023", "2023-10-09", "in_force"), ("limitation-act-1963", "1963-12-31", "not_commenced"),
                        ("limitation-act-1963", "1964-01-01", "in_force"), ("arbitration-act-1996", "1996-08-21", "not_commenced"),
                        ("arbitration-act-1996", "1996-08-22", "in_force"), ("partnership-act-1932", "1933-01-01", "commencement_unverified"),
                        ("dpdp-act-2023", "2026-01-01", "commencement_unverified")]:
    add("commencement", act=act, on=on, status=status)
for started, law, review in [("2023-01-01", None, True), ("2024-06-30", None, True), ("2024-07-01", "bsa-2023", False), ("2026-01-01", "bsa-2023", False)]:
    add("transitional_evidence_law", proceeding_started=started, act_key=law, requires_review=review)

Path(__file__).with_name("scenarios.jsonl").write_text("\n".join(json.dumps(s) for s in out) + "\n")
from collections import Counter

print(len(out), dict(Counter(s["kind"] for s in out)))
