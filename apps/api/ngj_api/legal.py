from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ngj.legal_engine import citations, registry
from ngj.legal_engine.loader import LEGAL_DATA
from ngj.legal_engine.models import Act, Provision
from ngj.legal_engine.search import provision_dict, search_provisions
from ngj.precedent_engine import authority, corpus
from ngj.precedent_engine.models import Judgment, JudgmentLink, JudgmentPage
from ngj.shared.db import get_session

router = APIRouter(prefix="/legal", tags=["legal library"])


def _act(session: Session, key: str) -> Act:
    act = session.scalar(select(Act).where(Act.key == key))
    if act is None:
        raise HTTPException(404, "Act not in the verified corpus")
    return act


@router.get("/acts")
def list_acts(session: Session = Depends(get_session)):
    counts = dict(session.execute(select(Provision.act_id, func.count()).group_by(Provision.act_id)).all())
    return [{
        "key": a.key, "title": a.title, "act_number": a.act_number, "act_year": a.act_year,
        "enactment_date": a.enactment_date, "commencement_date": a.commencement_date,
        "commencement_source_text": a.commencement_source_text, "repealed": a.repealed,
        "territory": a.territory, "source_url": a.source_url, "verified_on": a.retrieved_at.date(),
        "provisions": counts.get(a.id, 0), "pack_sha256": a.pack_sha256,
    } for a in session.scalars(select(Act).order_by(Act.act_year))]


@router.get("/acts/{key}/provisions")
def list_provisions(key: str, session: Session = Depends(get_session)):
    act = _act(session, key)
    rows = session.execute(select(Provision.number, Provision.title).where(Provision.act_id == act.id)
                           .order_by(Provision.order)).all()
    return [{"number": n, "title": t} for n, t in rows]


@router.get("/acts/{key}/provisions/{number}")
def get_provision(key: str, number: str, session: Session = Depends(get_session)):
    act = _act(session, key)
    p = session.scalar(select(Provision).where(Provision.act_id == act.id, Provision.number == number))
    if p is None:
        raise HTTPException(404, "No such provision in the verified corpus")
    return {**provision_dict(p, full=True), "source_html": p.source_html}


@router.get("/acts/{key}/status")
def act_status(key: str, on: date, session: Session = Depends(get_session)):
    return registry.status_on(_act(session, key), on)


@router.get("/evidence-law")
def evidence_law(proceeding_started: date, session: Session = Depends(get_session)):
    return registry.evidence_law_for(session, proceeding_started)


@router.get("/search")
def search(q: str = Query(min_length=2, max_length=500), act: list[str] | None = Query(None),
           k: int = Query(10, ge=1, le=50), session: Session = Depends(get_session)):
    return search_provisions(session, q, act, k)


class VerifyRequest(BaseModel):
    text: str = Field(max_length=200_000)


@router.post("/citations/verify")
def verify_citations(body: VerifyRequest, session: Session = Depends(get_session)):
    return [c.dict() for c in citations.verify(session, body.text)]


def _judgment(session: Session, key: str) -> Judgment:
    j = session.scalar(select(Judgment).where(Judgment.key == key))
    if j is None:
        raise HTTPException(404, "Judgment not in the verified corpus")
    return j


@router.get("/judgments")
def list_judgments(session: Session = Depends(get_session)):
    return [{**corpus.summary(j), "seed_topic": j.seed_topic, "pages": len(j.pages)}
            for j in session.scalars(select(Judgment).order_by(Judgment.decision_date))]


@router.get("/judgments/search")
def search_judgments(q: str = Query(min_length=2, max_length=500), decided_before: date | None = None,
                     k: int = Query(8, ge=1, le=30), session: Session = Depends(get_session)):
    return corpus.search_judgments(session, q, decided_before=decided_before, k=k)


@router.get("/judgments/{key}")
def get_judgment(key: str, forum_state: str | None = None, session: Session = Depends(get_session)):
    j = _judgment(session, key)
    cites = session.scalars(select(JudgmentLink).where(JudgmentLink.citing_id == j.id)).all()
    cited_by = session.execute(select(Judgment.key, Judgment.title, JudgmentLink.scr_page).join(
        JudgmentLink, JudgmentLink.citing_id == Judgment.id).where(JudgmentLink.cited_id == j.id)).all()
    in_corpus = {x.id: x.key for x in session.scalars(select(Judgment))}
    return {**corpus.summary(j), "petitioner": j.petitioner, "respondent": j.respondent, "cnr": j.cnr,
            "disposal_nature": j.disposal_nature, "seed_topic": j.seed_topic, "source_detail": j.source,
            "scr_pages": [p.scr_page for p in j.pages], "authority": authority.classify(j, forum_state).dict(),
            "treatment_mentions": j.treatment_mentions,
            "treatment_note": "Words such as 'overruled' found in this report. They are leads for a lawyer to check "
                              "and may refer to other cases. Later treatment of this case by other courts is not tracked.",
            "cites": [{"citation": c.cited_citation, "in_corpus": in_corpus.get(c.cited_id), "at_scr_page": c.scr_page} for c in cites],
            "cited_by": [{"key": k, "title": t, "at_scr_page": pg} for k, t, pg in cited_by],
            "not_extracted": "Ratio decidendi, obiter dicta and the issues decided are not machine-extracted; read the pages."}


@router.get("/judgments/{key}/pages/{scr_page}")
def judgment_page(key: str, scr_page: int, session: Session = Depends(get_session)):
    j = _judgment(session, key)
    page = session.scalar(select(JudgmentPage).where(JudgmentPage.judgment_id == j.id, JudgmentPage.scr_page == scr_page))
    if page is None:
        raise HTTPException(404, "That page is not part of this report")
    return {"key": key, "title": j.title, "citation": j.citation, "scr_page": scr_page, "text": page.text}


@router.get("/judgments/{a}/versus/{b}")
def precedent_battle(a: str, b: str, session: Session = Depends(get_session)):
    """Which of two Supreme Court decisions prevails if they truly conflict (bench strength rule)."""
    ja, jb = _judgment(session, a), _judgment(session, b)
    return {"a": {**corpus.summary(ja), "authority": authority.classify(ja).dict()},
            "b": {**corpus.summary(jb), "authority": authority.classify(jb).dict()},
            "if_they_conflict": authority.prevails(ja, jb),
            "note": "Whether the two decisions actually conflict, or can be distinguished on their facts, "
                    "is a legal question this rule does not answer."}


@router.get("/timeline")
def timeline(on: date, session: Session = Depends(get_session)):
    """Legal Knowledge Timeline: the corpus as it stood on a date."""
    acts = [registry.status_on(a, on) | {"enactment_date": a.enactment_date, "commencement_date": a.commencement_date}
            for a in session.scalars(select(Act).order_by(Act.act_year))]
    decided = [corpus.summary(j) for j in session.scalars(
        select(Judgment).where(Judgment.decision_date <= on).order_by(Judgment.decision_date))]
    later = session.scalar(select(func.count()).select_from(Judgment).where(Judgment.decision_date > on))
    return {"on": on, "acts": acts, "judgments_decided_by_then": decided, "judgments_decided_later": later,
            "limits": "Section-level amendment dates are not tracked: Act status is by commencement and repeal only, "
                      "and statute text is as published on the retrieval date."}


@router.get("/corpus")
def corpus_status(session: Session = Depends(get_session)):
    import hashlib
    locks = {n: hashlib.sha256((LEGAL_DATA / "manifests" / n).read_bytes()).hexdigest()
             for n in ("statutes.lock.json", "judgments.lock.json") if (LEGAL_DATA / "manifests" / n).exists()}
    everything = session.scalars(select(Act)).all()
    acts = [a for a in everything if a.key != "constitution-of-india"]
    articles = session.scalar(select(func.count()).select_from(Provision).join(Provision.act).where(
        Act.key == "constitution-of-india"))
    locks |= {n: hashlib.sha256((LEGAL_DATA / "manifests" / n).read_bytes()).hexdigest()
              for n in ("constitution.lock.json",) if (LEGAL_DATA / "manifests" / n).exists()}
    return {"acts": len(acts),
            "provisions": session.scalar(select(func.count()).select_from(Provision)) - articles,
            "constitutional_articles": articles,
            "judgments": session.scalar(select(func.count()).select_from(Judgment)),
            "judgment_pages": session.scalar(select(func.count()).select_from(JudgmentPage)),
            "statutes_retrieved": {"earliest": min(a.retrieved_at for a in acts), "latest": max(a.retrieved_at for a in acts)} if acts else None,
            "lock_sha256": locks,
            "not_in_corpus": ["The rest of the Constitution of India (only selected Articles are included)",
                              "Indian Evidence Act, 1872", "State tenancy Acts",
                              "Schedules, Orders and Rules", "High Court, tribunal and consumer commission decisions"]}
