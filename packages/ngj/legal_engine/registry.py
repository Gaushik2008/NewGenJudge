"""Which law applied on a given date, decided only from dates the source states plainly."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.legal_engine.models import Act, Provision


def status_on(act: Act, on: date) -> dict:
    """in_force | not_commenced | commencement_unverified | flagged_repealed, with the reason."""
    base = {"act_key": act.key, "title": act.title, "on": on.isoformat(), "source_url": act.source_url}
    if act.repealed:
        return {**base, "status": "flagged_repealed", "requires_review": True,
                "reason": "The source marks this Act repealed; savings clauses may still apply."}
    if act.commencement_date is None:
        return {**base, "status": "commencement_unverified", "requires_review": True,
                "reason": "Commencement is staged or not stated as one date at source: "
                          f"{act.commencement_source_text or 'no commencement text published'}"}
    if on < act.commencement_date:
        return {**base, "status": "not_commenced", "requires_review": False,
                "reason": f"Commenced on {act.commencement_date.isoformat()}, after the date asked about."}
    return {**base, "status": "in_force", "requires_review": False,
            "reason": f"Commenced on {act.commencement_date.isoformat()}; not marked repealed at source. "
                      "Amendments to individual sections are not date-tracked yet."}


def evidence_law_for(session: Session, proceeding_started: date) -> dict:
    """Evidence statute for a proceeding. The 2023 Adhiniyam replaced the 1872 Act; which one
    governs a proceeding that straddles commencement depends on the savings clause, so that
    case is always sent to review with the clause attached rather than decided here."""
    bsa = session.scalar(select(Act).where(Act.key == "bsa-2023"))
    if bsa is None or bsa.commencement_date is None:
        return {"status": "unverified", "requires_review": True, "reason": "BSA 2023 is not in the corpus."}
    savings = session.scalar(select(Provision).where(Provision.act_id == bsa.id, Provision.title.ilike("%repeal%")))
    savings_ref = {"number": savings.number, "title": savings.title, "source_url": savings.source_url} if savings else None
    if proceeding_started >= bsa.commencement_date:
        return {"act_key": "bsa-2023", "status": "in_force", "requires_review": False, "savings_clause": savings_ref,
                "reason": f"Proceeding began on or after {bsa.commencement_date.isoformat()}."}
    return {"act_key": None, "status": "prior_law", "requires_review": True, "savings_clause": savings_ref,
            "reason": f"Proceeding began before the Adhiniyam commenced ({bsa.commencement_date.isoformat()}). "
                      "The Indian Evidence Act, 1872 is not in the verified corpus; read the savings clause "
                      "and obtain qualified review."}
