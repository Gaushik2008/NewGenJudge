"""What has actually been established about a citation. Five separate questions, never merged
into one tick:

1. exists                 the provision or judgment (and paragraph or page) is in the corpus
2. text_matches           words quoted from it are really there (None when nothing was quoted)
3. supports_proposition   the cited passage shares the point's distinctive words (a lexical test)
4. legally_applicable     nothing known rules it out: the Act was in force and the section's text
                          stood at the dispute date; the judgment is from a court that binds or
                          persuades, was decided before the relevant date, and no adverse later
                          treatment is recorded. "Nothing known" is not the same as "confirmed".
5. professionally_reviewed  a declared reviewer has approved it in the reviewer workspace

Levels 3 and 4 are screens, not legal opinions; only level 5 involves a person.
"""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.debate_engine import support
from ngj.legal_engine import registry
from ngj.legal_engine.models import Act, Provision
from ngj.precedent_engine import authority
from ngj.precedent_engine.models import Judgment, JudgmentHolding, JudgmentPage, JudgmentParagraph


def statute(session: Session, act_key: str, number: str, said: str, dispute_date: date | None) -> dict:
    row = session.execute(select(Provision, Act).join(Provision.act).where(Act.key == act_key, Provision.number == number)).first()
    if row is None:
        return {"exists": False}
    p, _ = row
    out = {"exists": True, "text_matches": None,
           "supports_proposition": support.page_addresses_point(said, f"{p.title} {p.text}"),
           "professionally_reviewed": False}
    if dispute_date is None:
        out |= {"legally_applicable": None, "applicability_note": "No dispute date was given, so the version in force could not be checked."}
    else:
        t = registry.provision_on(session, act_key, number, dispute_date)
        ok = t["act_on_dispute_date"]["status"] == "in_force" and t["text_on_dispute_date"]["status"] in ("text_applicable", "no_amendments_recorded")
        out |= {"legally_applicable": True if ok else None if t["act_on_dispute_date"]["status"] == "commencement_unverified" else False,
                "applicability_note": t["act_on_dispute_date"]["reason"] + " " + t["text_on_dispute_date"]["explanation"]}
    return out


def judgment(session: Session, ref: dict, said: str, forum_state: str | None, as_of: date | None) -> dict:
    j = session.scalar(select(Judgment).where(Judgment.key == ref["key"]))
    if j is None:
        return {"exists": False}
    passage = None
    if ref.get("paragraph"):
        para = session.scalar(select(JudgmentParagraph).where(JudgmentParagraph.judgment_id == j.id, JudgmentParagraph.number == ref["paragraph"]))
        passage = para.text if para else None
    elif ref.get("scr_page") is not None:
        page = session.scalar(select(JudgmentPage).where(JudgmentPage.judgment_id == j.id, JudgmentPage.scr_page == ref["scr_page"]))
        passage = page.text if page else None
    auth = authority.classify(j, forum_state, session)
    treatment = authority.treatment_of(session, j)
    in_time = as_of is None or j.decision_date < as_of
    reviewed = bool(session.scalar(select(JudgmentHolding.id).where(JudgmentHolding.judgment_id == j.id,
                                                                    JudgmentHolding.review_status == "reviewer_approved")))
    return {"exists": True, "text_matches": True if ref.get("quote") else None,  # an unmatched quotation was removed at validation
            "supports_proposition": support.page_addresses_point(said, passage) if passage else None,
            "legally_applicable": bool(in_time and auth.status in ("binding", "persuasive") and not treatment["negative"]),
            "authority": auth.status, "treatment": treatment["status"],
            "applicability_note": auth.basis + (" " + " ".join(auth.flags) if auth.flags else ""),
            "professionally_reviewed": reviewed}


def summarise(levels: list[dict]) -> dict:
    """Counts for a set of citations, one count per question, with None answers counted apart."""
    out = {"citations": len(levels)}
    for q in ("exists", "text_matches", "supports_proposition", "legally_applicable", "professionally_reviewed"):
        vals = [x.get(q) for x in levels]
        out[q] = {"yes": sum(v is True for v in vals), "no": sum(v is False for v in vals), "not_determined": sum(v is None for v in vals)}
    return out
