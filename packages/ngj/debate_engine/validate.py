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


def check_passage(corpus: Corpus, j) -> list[str]:
    """Paragraph must exist as printed; quoted words must be in the judgment (and in that paragraph
    when one is given). A reference that fails keeps the case but loses the paragraph or quote."""
    from ngj.precedent_engine import structure
    from ngj.precedent_engine.models import JudgmentParagraph
    problems = []
    judgment = corpus.session.scalar(select(Judgment).where(Judgment.key == j.key))
    paras = corpus.session.scalars(select(JudgmentParagraph).where(JudgmentParagraph.judgment_id == judgment.id)).all()
    para = None
    if getattr(j, "paragraph", None):
        label = j.paragraph.strip().rstrip(".").lstrip("¶ ").removeprefix("para").strip()
        para = next((p for p in paras if p.number == label), None)
        if para is None:
            problems.append(f"{j.key}: paragraph {j.paragraph!r} does not exist in that judgment"
                            + ("" if paras else " (it has no numbered paragraphs; cite by page)") + "; paragraph reference dropped")
            j.paragraph = None
        else:
            j.paragraph, j.scr_page = para.number, para.page
    if getattr(j, "quote", None):
        pages = [(p.scr_page, p.text) for p in corpus.session.scalars(
            select(JudgmentPage).where(JudgmentPage.judgment_id == judgment.id).order_by(JudgmentPage.scr_page))]
        found = structure.find_quote(j.quote, pages, [structure.Para(p.number, p.ordinal, p.page, p.start, p.text) for p in paras])
        if found is None:
            problems.append(f"{j.key}: the quoted words are not in that judgment; quotation dropped")
            j.quote = None
        elif para is not None and found["paragraph"] not in (None, para.number):
            problems.append(f"{j.key}: the quoted words are in paragraph {found['paragraph']}, not {para.number}; reference corrected")
            j.paragraph, j.scr_page = found["paragraph"], found["page"]
        else:
            j.scr_page = found["page"] or j.scr_page
            j.paragraph = j.paragraph or found["paragraph"]
    relied = next((p for p in paras if p.number == j.paragraph), None) if getattr(j, "paragraph", None) else None
    role = structure.passage_role(relied.text) if relied else "unclassified"
    if role == "party_submission":
        problems.append(f"{j.key}: paragraph {relied.number} reports what a party argued, not what the Court found; "
                        "it is not authority for the proposition")
    elif role == "separate_or_dissenting_opinion":
        problems.append(f"{j.key}: paragraph {relied.number} may be from a separate or dissenting opinion; needs review before it is relied on")
    return problems


def resolve_passage(j, shown: set[str] | None) -> list[str]:
    """A passage id chosen from the list the agent was shown becomes the paragraph or page reference; the agent's own
    paragraph number is never trusted. `shown` None means the caller does not track what was shown (older callers)."""
    problems = []
    if j.passage:
        key, sep, where = j.passage.partition("#") if "#" in j.passage else j.passage.partition("@")
        if shown is not None and j.passage not in shown or not where:
            problems.append(f"{j.key}: passage {j.passage!r} is not one of the passages retrieved for this proceeding; reference dropped")
            j.passage = j.paragraph = None
        else:
            j.key = key
            j.paragraph, j.scr_page = (where, j.scr_page) if sep == "#" else (None, int(where) if where.isdigit() else j.scr_page)
    elif shown is not None and j.paragraph and not j.quote:
        problems.append(f"{j.key}: a paragraph number was given without a retrieved passage id; paragraph reference dropped")
        j.paragraph = None
    return problems


def check(corpus: Corpus, item: Point | Finding, citable_evidence: set[int], passages: set[str] | None = None) -> tuple[bool, list[str]]:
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
        problems += resolve_passage(j, passages)
        pages = corpus.judgment_pages.get(j.key)
        if pages is None:
            problems.append(f"cited a judgment not in the verified corpus: {j.key}")
            continue
        if j.scr_page is not None and j.scr_page not in pages:
            problems.append(f"{j.key}: page {j.scr_page} is not in that report; page reference dropped")
            j.scr_page = None
        problems += check_passage(corpus, j)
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
