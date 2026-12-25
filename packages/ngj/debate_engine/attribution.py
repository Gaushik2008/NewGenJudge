"""FactAttributionGuard: which party a fact helps is checked before the fact may decide anything.

Seen with a real model (judge case J2): the buyer's own email said he had used the headphones.
That fact was listed under an element the buyer had to show, marked established, and counted for
the buyer. Who did something and whom it helps are different questions, so every fact relied on
in an assessment is recorded with both, and the second is checked twice:

- the assessor says which party the fact favours;
- a verifier, shown only the parties' positions, the issue and the passage (not the element, not
  the burden, not the assessor's answer), says the same thing independently.

A fact supports an element only when its passage is really in the cited document, the document
is not disputed, and both readings agree. Otherwise it is unresolved and supports nothing.
Mentioning a party is never taken as supporting that party.
"""
import re

from ngj.debate_engine.support import _amounts, _norm
from ngj.temporal_engine.engine import parse_dates

OTHER = {"A": "B", "B": "A"}


def fact_id(issue_id: str, element: int, n: int) -> str:
    return f"{issue_id}-E{element}-F{n}"


def record(fid: str, issue_id: str, element: dict, fact: dict, rows: dict[int, dict], vote: str | None) -> dict:
    row = rows.get(fact["evidence_id"])
    passage = re.sub(r"\s+", " ", fact["passage"]).strip()
    found = bool(row) and len(_norm(passage).split()) >= 3 and _norm(passage) in _norm(row["text"])
    favours = fact["favours"]
    if not found:
        verification = "unverified: the passage is not in the cited document"
    elif vote is None:
        verification = "unverified: no independent reading of whom the fact favours"
    elif vote != favours:
        verification = f"unresolved: the assessor read it as favouring {favours}, the verifier as favouring {vote}"
    elif row.get("stance") == "disputed":
        verification = "disputed: the other party disputes this document"
    else:
        verification = "verified"
    burden = element["burden_on"]
    dates = [str(m.value) for m in parse_dates(passage) if m.value] if found else []
    return {
        "fact_id": fid, "evidence_id": fact["evidence_id"], "passage": passage, "relevant_party": fact.get("actor", "unknown"),
        "subject": fact.get("subject", ""), "action": fact.get("action", ""), "object": fact.get("object", ""),
        "date": dates[0] if dates else None, "amount": [f"{a:f}" for a in sorted(_amounts(passage))] if found else [],
        "issue_id": issue_id, "element": element["element"], "burden_on": burden,
        "favours": favours, "verifier_favours": vote,
        # relative to the party who has to show the element, on the reading both agree on
        "relation": "supporting" if favours == burden else "adverse" if favours == OTHER[burden] else "neutral",
        "status": {"admitted": "admitted", "disputed": "disputed"}.get((row or {}).get("stance"), "not_answered"),
        "verification": verification,
    }


def resolve(issue_id: str, elements: list[dict], rows: dict[int, dict], votes: dict[str, str]) -> tuple[list[dict], list[dict], list[str]]:
    """Recompute each element's status from its checked facts. Returns (elements, fact records, guards)."""
    records, guards = [], []
    for n, e in enumerate(elements, 1):
        mine = [record(fact_id(issue_id, n, k), issue_id, e, f, rows, votes.get(fact_id(issue_id, n, k)))
                for k, f in enumerate(e.get("facts") or [], 1)]
        records += mine
        good = [r for r in mine if r["verification"] == "verified"]
        supporting = [r for r in good if r["relation"] == "supporting"]
        adverse = [r for r in good if r["relation"] == "adverse"]
        disputed = [r for r in mine if r["verification"].startswith("disputed") and r["relation"] == "supporting"]
        e["evidence_for"] = sorted({r["evidence_id"] for r in supporting})
        e["evidence_against"] = sorted({r["evidence_id"] for r in adverse})
        claimed = e["status"]
        if claimed == "established" and not supporting:
            why = ("no fact was given for it" if not mine else
                   "it rests on a disputed document" if disputed else
                   "; ".join(sorted({r["verification"] for r in mine if r["verification"] != "verified"})) or
                   "the facts given go against the party who has to show it")
            e["status"] = "contested" if disputed or adverse else "not_shown"
            guards.append(f"element not treated as established ({why}): {e['element'][:80]}")
        elif claimed == "established" and adverse:
            e["status"] = "contested"
            guards.append(f"element treated as contested (a verified fact goes against it): {e['element'][:80]}")
    return elements, records, guards
