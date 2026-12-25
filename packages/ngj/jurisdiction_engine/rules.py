"""Forum and limitation pointers by fixed rules. Every pointer carries the provision it rests
on, taken from the corpus at run time; a rule whose provision is missing is not emitted.
Monetary thresholds are never stated here: they change by notification and must be checked."""
import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.cases.models import Case
from ngj.evidence_engine.models import Evidence
from ngj.legal_engine.models import Act, Provision

RULES_VERSION = "2026-12-25.1"


def _ref(session: Session, act_key: str, number: str) -> dict | None:
    row = session.execute(select(Provision, Act).join(Provision.act).where(
        Act.key == act_key, Provision.number == number)).first()
    if row is None:
        return None
    p, a = row
    return {"act_key": act_key, "number": number, "title": p.title, "act_title": a.title, "source_url": p.source_url}


def _years_after(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 February
        return d.replace(year=d.year + years, day=28)


def assess(session: Session, case: Case, today: date | None = None) -> dict:
    today = today or date.today()
    forums, flags, limitation = [], [], []

    def add(forum: str, why: str, refs: list[tuple[str, str]], review: str | None = None):
        found = [r for r in (_ref(session, *x) for x in refs) if r]
        if found:
            forums.append({"forum": forum, "why": why, "provisions": found, "check": review})

    texts = " ".join(e.text for e in session.scalars(select(Evidence).where(
        Evidence.case_id == case.id, Evidence.disclosed.is_(True))))
    if re.search(r"\barbitrat(ion|or|e)\b", texts, re.IGNORECASE):
        add("Arbitration", "A disclosed document mentions arbitration. If there is a valid arbitration agreement "
            "covering this dispute, a court may have to refer the parties to arbitration.",
            [("arbitration-act-1996", "7"), ("arbitration-act-1996", "8")],
            "Whether the clause is valid and covers this dispute is a legal question.")
    if case.category == "consumer":
        add("Consumer Commission", "The dispute is described as a consumer complaint.",
            [("consumer-protection-act-2019", "34"), ("consumer-protection-act-2019", "35")],
            "Which Commission (District, State or National) depends on a monetary limit set by rules that "
            "change; check the limit in force. Whether the complainant is a 'consumer' must also be checked.")
        s69 = session.scalar(select(Provision).join(Provision.act).where(
            Act.key == "consumer-protection-act-2019", Provision.number == "69"))
        if s69 and "two years" in s69.text and case.dispute_date:
            last = _years_after(case.dispute_date, 2)
            limitation.append({
                "rule": "Consumer complaint: two years from the date the cause of action arose",
                "provision": _ref(session, "consumer-protection-act-2019", "69"),
                "cause_of_action_date_used": case.dispute_date.isoformat(), "last_day": last.isoformat(),
                "status": "within_time" if today <= last else "out_of_time_unless_delay_condoned",
                "assumption": "The dispute date given by the party is taken as the date the cause of action arose."})
    add("Civil court", "Civil courts try all suits of a civil nature unless barred.",
        [("cpc-1908", "9"), ("cpc-1908", "15"), ("cpc-1908", "20")],
        "Which court depends on the value of the claim and on where the defendant resides or the cause of "
        "action arose; value limits differ by State and change.")
    if case.category in ("contract", "money_recovery") and re.search(
            r"\b(supplier|supply|purchase order|merchant|trader|distribut|franchis|commercial)\b",
            f"{case.summary} {texts}", re.IGNORECASE):
        add("Commercial Court", "The dispute may be a 'commercial dispute' of specified value.",
            [("commercial-courts-act-2015", "2"), ("commercial-courts-act-2015", "12A")],
            "Depends on the definition of commercial dispute and the specified value in force. Pre-institution "
            "mediation may be mandatory where no urgent interim relief is sought.")
    add("Mediation", "Parties may agree to mediate at any stage.", [("mediation-act-2023", "5")])
    if not limitation:
        ref = _ref(session, "limitation-act-1963", "3")
        limitation.append({
            "rule": "The period depends on the article of the Schedule to the Limitation Act that fits the claim",
            "provision": ref, "status": "not_computed",
            "assumption": "The Schedule to the Limitation Act is not in the verified corpus, so no period is computed."})
        flags.append("Limitation has not been computed for this claim; have it checked before relying on the assessment.")
    if case.category == "rental":
        flags.append("State tenancy law applies to rental disputes. The Tamil Nadu tenancy Act is not in the "
                     "verified corpus, so tenancy-specific forums and rules are not covered.")
    if not case.state:
        flags.append("No State was given, so territorial jurisdiction was not considered.")
    if case.dispute_date is None:
        flags.append("No dispute date was given, so time limits were not considered.")
    return {"rules_version": RULES_VERSION, "as_of": today.isoformat(), "forums": forums, "limitation": limitation,
            "flags": flags, "requires_review": True,
            "note": "Pointers only. Forum and limitation questions need review by a qualified lawyer."}
