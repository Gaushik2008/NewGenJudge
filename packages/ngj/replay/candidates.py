"""Semi-automated replay preparation.

For a Supreme Court report with an official headnote, a *candidate* packet is assembled by rule:
the reporter's summary of the facts and of what happened below (the part of the headnote before
"HELD"), with the parties' names replaced, sentences that state this Court's own result removed,
and an outcome-leakage report attached. Nothing is written by a model.

A candidate is NOT a verified evaluation packet. It becomes runnable only after a declared
reviewer approves it in the reviewer workspace (target type `replay_packet`), and it stays
labelled as prepared by rule from the headnote. The two hand-written packets under
legal_data/replay/ are separate and are labelled as such.
"""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.precedent_engine.models import Judgment, JudgmentHolding
from ngj.review.models import Review

OUTCOME = re.compile(r"\b(this court|allow(ed|ing) the appeal|dismiss(ed|ing) the appeal|appeal (is|was|stands) (allowed|dismissed)|"
                     r"set(ting)? aside|we hold|is upheld|are upheld|restored|quashed|remand(ed)?|disposed of|"
                     r"supreme court (held|allowed|dismissed)|not sustainable|liable to be|is justified|was justified|"
                     r"rightly|wrongly|erred|in error)\b|\bheld\s*[:,–-]", re.IGNORECASE)
_HELD_INLINE = re.compile(r"\b(on appeal,?\s*)?held\s*[:,–-]", re.IGNORECASE)
IDENTIFIERS = re.compile(r"\[\d{4}\]\s*\d*\s*S\.?C\.?R\.?\s*\d+|\b\d{4}\s*INSC\s*\d+|\bAIR\s+\d{4}|\(\d{4}\)\s*\d+\s*SCC\s*\d+", re.IGNORECASE)
STOP = {"union", "india", "state", "others", "another", "limited", "company", "private", "corporation", "authority", "development",
        "through", "director", "secretary", "anr", "ors", "etc", "legal", "representatives", "versus", "government", "board", "bank"}


def _names(j: Judgment) -> dict[str, str]:
    out = {}
    for label, text in (("Party A", j.petitioner or ""), ("Party B", j.respondent or "")):
        for w in re.findall(r"[A-Za-z]{4,}", text):
            if w.lower() not in STOP:
                out[w] = label
    return out


def build(session: Session, j: Judgment) -> dict | None:
    summary = session.scalar(select(JudgmentHolding).where(JudgmentHolding.judgment_id == j.id,
                                                           JudgmentHolding.kind == "reporter_headnote_summary"))
    if summary is None or len(summary.text) < 500:
        return None
    text = summary.text
    # Everything up to and including the bench line (page furniture, cause title, appeal number,
    # date, judges) identifies the case: the narrative starts after it.
    bench = re.search(r"\[[^\]]{5,300}?(?:JJ?\.|CJI|C\.J\.I\.?)[^\]]{0,40}\]", text)
    if bench is None:
        return None
    narrative = text[bench.end():]
    cut = _HELD_INLINE.search(narrative)          # modern headnotes run "... – On appeal, held: ..." in one paragraph
    if cut:
        narrative = narrative[: cut.start()]
    sentences = [s.strip() for s in re.split(r"(?<=[.;])\s+(?=[A-Z])|\s+[–—]\s+", narrative) if len(s.strip()) > 25]
    removed = [s for s in sentences if OUTCOME.search(s)]
    kept = [s for s in sentences if not OUTCOME.search(s)]
    facts = " ".join(kept)
    for name, label in sorted(_names(j).items(), key=lambda kv: -len(kv[0])):
        facts = re.sub(rf"\b{re.escape(name)}\b", label, facts, flags=re.IGNORECASE)
    facts = re.sub(r"\b(the )?appellants?\b", "Party A", facts, flags=re.IGNORECASE)
    facts = re.sub(r"\b(the )?respondents?\b", "Party B", facts, flags=re.IGNORECASE)
    facts = IDENTIFIERS.sub("[citation removed]", facts)
    leaks = sorted({m.group(0).lower() for m in OUTCOME.finditer(facts)} |
                   {n.lower() for n in _names(j) if re.search(rf"\b{re.escape(n)}\b", facts, re.IGNORECASE)})
    approved = session.scalar(select(Review).where(Review.target_type == "replay_packet", Review.target_id == j.key)
                              .order_by(Review.id.desc()))
    return {"key": j.key, "decision_date": j.decision_date.isoformat(), "facts": facts[:6000],
            "sentences_removed_as_outcome_revealing": len(removed), "characters": len(facts),
            "leakage_report": {"words_still_present": leaks, "clean": not leaks},
            "prepared": "By rule from the official reporter's headnote. No model wrote any of it. Not independently verified.",
            "review_status": {"approved": "reviewer_approved", "disputed": "reviewer_disputed", "corrected": "reviewer_corrected",
                              "needs_more_work": "reviewer_needs_more_work"}[approved.verdict] if approved else "unreviewed_candidate",
            "usable_for_evaluation": bool(approved and approved.verdict in ("approved", "corrected")),
            "hidden_until_reveal": {"title": j.title, "citation": j.citation, "disposal": j.disposal_nature,
                                    "holdings": session.scalar(select(JudgmentHolding.id).where(
                                        JudgmentHolding.judgment_id == j.id, JudgmentHolding.kind == "reporter_headnote_holding")) is not None}}


def all_candidates(session: Session, only_clean: bool = False) -> list[dict]:
    out = []
    for j in session.scalars(select(Judgment).where(Judgment.court.like("%Supreme Court%")).order_by(Judgment.decision_date)):
        c = build(session, j)
        if c and c["characters"] >= 600 and c["hidden_until_reveal"]["holdings"] and (c["leakage_report"]["clean"] or not only_clean):
            out.append(c)
    return out
