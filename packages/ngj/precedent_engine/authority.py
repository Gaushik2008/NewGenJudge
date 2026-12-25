"""PrecedentAuthorityEngine: weight of a judgment for a given forum, by fixed rules.

What it decides: binding vs persuasive from the court hierarchy, and which of two Supreme Court
decisions prevails by bench strength. What it does NOT decide: whether a case has in fact been
overruled. That comes only from `legal_data/manifests/treatments.json`, entries a lawyer has
checked. Text mentions of "overruled" etc. are surfaced as leads and make the status `uncertain`.
"""
import json
from dataclasses import asdict, dataclass, field

from ngj.legal_engine.loader import LEGAL_DATA
from ngj.precedent_engine.corpus import RELIABLE
from ngj.precedent_engine.models import Judgment

STATUSES = ("binding", "persuasive", "distinguishable", "overruled", "superseded", "conflicting",
            "unverified", "uncertain")
# Statutes named in older judgments that have since been replaced. The replacement is a fact
# from the corpus (the new Act's repeal section); its effect on a given precedent is for review.
REPLACED_STATUTES = {
    "Consumer Protection Act, 1986": "consumer-protection-act-2019",
    "Evidence Act, 1872": "bsa-2023",
    "Arbitration Act, 1940": "arbitration-act-1996",
    "Specific Relief Act, 1877": "specific-relief-act-1963",
    "Limitation Act, 1908": "limitation-act-1963",
}


@dataclass
class Authority:
    key: str
    status: str
    basis: str
    flags: list[str] = field(default_factory=list)
    requires_review: bool = False

    def dict(self) -> dict:
        return asdict(self)


def article_141() -> str | None:
    """The text of Article 141 from the corpus pack, or None if the pack is absent."""
    path = LEGAL_DATA / "constitution/selected-articles.json"
    if not path.exists():
        return None
    art = next((p for p in json.loads(path.read_text())["provisions"] if p["number"] == "141"), None)
    return " ".join(art["text"].split("—", 1)[1].split()) if art else None


def verified_treatments() -> dict[str, dict]:
    path = LEGAL_DATA / "manifests/treatments.json"
    return {t["key"]: t for t in json.loads(path.read_text())["treatments"]} if path.exists() else {}


NEGATIVE = {"overruled", "reversed", "disapproved", "per_incuriam", "not_followed", "doubted", "limited"}


def treatment_of(session, j: Judgment) -> dict:
    """What later judgments in the corpus say about this one, from reporter headnotes. Coverage is
    only as wide as the corpus: silence here does not mean the case is still good law."""
    from sqlalchemy import select

    from ngj.precedent_engine.models import Judgment as J
    from ngj.precedent_engine.models import Treatment
    rows = session.execute(select(Treatment, J).join(J, J.id == Treatment.citing_id).where(Treatment.cited_id == j.id)).all()
    later = sum(1 for (x,) in session.execute(select(J.decision_date).where(J.decision_date > j.decision_date)))
    notes = [{"by": c.key, "by_title": c.title, "by_citation": c.citation, "decided": c.decision_date.isoformat(),
              "bench_strength": c.bench_strength, "treatment": t.treatment, "passage": t.passage, "source": t.source,
              "review_status": t.review_status, "treatment_id": t.id} for t, c in rows]
    negative = [n for n in notes if n["treatment"] in NEGATIVE]
    return {"notes": sorted(notes, key=lambda n: n["decided"]), "negative": negative,
            "status": "adverse_treatment_recorded" if negative else "treated_without_adverse_note" if notes else "treatment_unknown",
            "coverage": f"Checked against {later} later judgment(s) in this corpus only. Subsequent treatment elsewhere is unknown."}


def classify(j: Judgment, forum_state: str | None = None, session=None) -> Authority:
    if j.verification_status not in RELIABLE:
        return Authority(j.key, "unverified", "The text has not been verified against an official source.", [], True)
    treatment = verified_treatments().get(j.key)
    if treatment:
        return Authority(j.key, treatment["status"], treatment["basis"], [f"Reviewed by: {treatment['reviewed_by']}"])
    flags = []
    text_head = " ".join(p.text for p in j.pages[:6])
    for old, new in REPLACED_STATUTES.items():
        if old in text_head:
            flags.append(f"Decided with reference to the {old}, since replaced ({new}). "
                         "Whether the principle carries over needs review.")
    if "Supreme Court" in j.court:
        status = "binding"
        basis = ("Law declared by the Supreme Court binds all courts in India (Constitution, Article 141). "
                 "Only the ratio binds, not every observation.")
        if (art := article_141()):
            basis += f' Article 141 reads: "{art}"'
        if j.bench_strength is None:
            flags.append("Bench strength could not be read from the report; do not rank this against "
                         "another Supreme Court decision without checking.")
    else:
        home = {"madras high court": "tamil nadu"}.get(j.court.lower(), j.court.lower())
        same = bool(forum_state) and forum_state.lower() in (home, j.court.lower())
        status = "binding" if same else "persuasive"
        basis = ("Decision of the jurisdictional High Court: binds courts subordinate to it; a single judge is bound by a "
                 "Division Bench of the same court." if same
                 else "Decision of a High Court of another State, or no forum State given: persuasive only.")
        if j.verification_status == "mirror_sourced_court_copy":
            flags.append("Court copy obtained from a public mirror of eCourts; it has no reporter citation and has not been "
                         "compared with the court's own site.")
    if session is not None:
        t = treatment_of(session, j)
        if t["negative"]:
            n = t["negative"][0]
            flags.append(f"A later judgment in the corpus records this case as {n['treatment'].replace('_', ' ')} "
                         f"({n['by_title']}, {n['decided']}): \"{n['passage'][:160]}\". Extracted from the reporter's headnote "
                         "and not yet confirmed by a reviewer; do not rely on this case without checking.")
            status = "uncertain"
        elif not t["notes"]:
            flags.append("Subsequent treatment unknown: no later judgment in this corpus discusses it.")
    if j.treatment_mentions:
        flags.append(f"The report itself uses treatment language ({j.treatment_mentions[0]['term']!r}, "
                     f"SCR p. {j.treatment_mentions[0]['scr_page']}); that may refer to other cases.")
    return Authority(j.key, status, basis, flags, requires_review=bool(flags))


def prevails(a: Judgment, b: Judgment) -> dict:
    """Between two Supreme Court decisions said to conflict. A later decision does not win by
    being later; a smaller bench cannot overrule a larger one."""
    if "Supreme Court" not in a.court or "Supreme Court" not in b.court:
        return {"prevails": None, "status": "uncertain", "requires_review": True,
                "reason": "The rule applied here covers Supreme Court benches only."}
    if a.bench_strength is None or b.bench_strength is None:
        return {"prevails": None, "status": "uncertain", "requires_review": True,
                "reason": "Bench strength of at least one decision is unknown."}
    if a.bench_strength != b.bench_strength:
        big = a if a.bench_strength > b.bench_strength else b
        return {"prevails": big.key, "status": "binding", "requires_review": False,
                "reason": f"A bench of {big.bench_strength} prevails over a smaller bench, whichever came later."}
    return {"prevails": None, "status": "conflicting", "requires_review": True,
            "reason": f"Both are benches of {a.bench_strength}. A later co-equal bench cannot overrule the "
                      "earlier one; a true conflict needs reference to a larger bench."}
