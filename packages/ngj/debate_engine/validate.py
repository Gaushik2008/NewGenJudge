"""Reference checking. An agent cannot cite evidence it may not cite, a provision that is not in
the corpus, or a judgment that is not in the corpus: such references are removed and logged,
and prose that names an unverifiable authority gets the whole point rejected."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.debate_engine.schemas import Finding, Point
from ngj.legal_engine import citations
from ngj.legal_engine.models import Act, Provision
from ngj.precedent_engine.corpus import find_by_citation
from ngj.precedent_engine.models import Judgment, JudgmentPage


class Corpus:
    def __init__(self, session: Session, allowed_judgments: set[str] | None = None):
        self.session = session
        self.provisions = {(key, number) for key, number in session.execute(
            select(Act.key, Provision.number).join(Provision.act))}
        self.judgment_pages: dict[str, set[int]] = {}
        for key, page in session.execute(select(Judgment.key, JudgmentPage.scr_page).join(JudgmentPage.judgment)):
            if allowed_judgments is None or key in allowed_judgments:
                self.judgment_pages.setdefault(key, set()).add(page)


def check(corpus: Corpus, item: Point | Finding, citable_evidence: set[int]) -> tuple[bool, list[str]]:
    """Cleans `item` in place. Returns (keep?, problems)."""
    problems = []
    for attr in ("evidence_ids", "opposing_evidence_ids"):
        ids = getattr(item, attr, None)
        if ids is None:
            continue
        bad = [i for i in ids if i not in citable_evidence]
        if bad:
            problems.append(f"cited evidence that does not exist or may not be cited: {bad}")
            setattr(item, attr, [i for i in ids if i in citable_evidence])
    bad = [s for s in item.statutes if (s.act_key, s.number) not in corpus.provisions]
    if bad:
        problems.append("cited provisions not in the verified corpus: " + ", ".join(f"{s.act_key} s.{s.number}" for s in bad))
        item.statutes = [s for s in item.statutes if s not in bad]
    kept = []
    for j in item.judgments:
        pages = corpus.judgment_pages.get(j.key)
        if pages is None:
            problems.append(f"cited a judgment not in the verified corpus: {j.key}")
            continue
        if j.scr_page is not None and j.scr_page not in pages:
            problems.append(f"{j.key}: page {j.scr_page} is not in that report; page reference dropped")
            j.scr_page = None
        kept.append(j)
    item.judgments = kept
    prose = f"{getattr(item, 'claim', '')} {item.reasoning}"
    for c in citations.verify(corpus.session, prose):
        if c.kind == "statute" and c.status != "verified":
            problems.append(f"text cites {c.raw!r}, which is not in the verified corpus")
            return False, problems
        if c.kind == "case":
            j = find_by_citation(corpus.session, c.raw)
            if j is None or j.key not in corpus.judgment_pages:
                problems.append(f"text cites {c.raw!r}, which is not in the verified corpus")
                return False, problems
    if isinstance(item, Point) and item.basis == "evidence" and not item.evidence_ids:
        item.basis = "allegation"
        problems.append("claimed an evidence basis without citable evidence; reclassified as an allegation")
    return True, problems
