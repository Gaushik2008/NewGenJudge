"""Argument graph: which points are still standing after the challenges, by rule.

Built from the stored arguments only; no model is asked. Each argument is a node with its conclusion and premises (the
documents, provisions and judgment passages it cites, and how the checks read them). Edges say how arguments relate:
a challenge rebuts its target, or undercuts it when the ground is that the target's support is missing or its authority
does not apply; a rebuttal rebuts the challenge it refutes, qualifies it when it only partly refutes it, and concedes
when its side gives the point up. Standing is Dung's grounded semantics over the attack edges: an argument is defensible
if every argument attacking it is defeated, defeated if some defensible argument attacks it, otherwise undecided.

Counting arguments proves nothing about who is right. The graph shows where the parties actually still disagree, so a
further round can be aimed there or skipped.
"""
UNDERCUT = {"unsupported_fact", "missing_legal_element", "inapplicable_precedent", "distinguishable_precedent"}


def build(arguments: list[dict]) -> dict:
    by_ref = {a["ref"]: a for a in arguments}
    nodes = [{"id": a["ref"], "side": a["side"], "kind": a["kind"], "issue": a["issue_id"], "conclusion": a["claim"],
              "premises": {"evidence": a["refs"]["evidence_ids"],
                           "statutes": [f"{s['act_key']} s.{s['number']}" for s in a["refs"]["statutes"]],
                           "judgment_passages": [j.get("passage") or j["key"] for j in a["refs"]["judgments"]],
                           "evidence_reading": (a["refs"].get("support") or {}).get("classification")},
              # an assertion with nothing behind it defeats nothing
              "can_attack": a["basis"] != "allegation" or bool(a["refs"]["evidence_ids"])} for a in arguments]
    edges = []
    for a in arguments:
        target = a.get("responds_to")
        if target not in by_ref:
            continue
        if a["kind"] == "challenge":
            edges.append({"from": a["ref"], "to": target, "type": "undercuts" if a.get("ground") in UNDERCUT else "rebuts", "ground": a.get("ground")})
        elif a["kind"] == "rebuttal":
            kind = {"refuted": "rebuts", "partially_refuted": "qualifies", "conceded": "concedes", "accepted": "concedes"}.get(a.get("outcome"), "answers")
            edges.append({"from": a["ref"], "to": target, "type": kind})
    attackers: dict[str, list[str]] = {n["id"]: [] for n in nodes}
    able = {n["id"] for n in nodes if n["can_attack"]}
    for e in edges:
        if e["type"] in ("rebuts", "undercuts") and e["from"] in able:
            attackers[e["to"]].append(e["from"])
    label: dict[str, str] = {}
    changed = True
    while changed:      # grounded labelling: repeat until nothing more can be decided
        changed = False
        for n, att in attackers.items():
            if n in label:
                continue
            if all(label.get(x) == "defeated" for x in att):
                label[n], changed = "defensible", True
            elif any(label.get(x) == "defensible" for x in att):
                label[n], changed = "defeated", True
    for n in nodes:
        n["standing"] = label.get(n["id"], "undecided")
    conceded = {e["to"] for e in edges if e["type"] == "concedes"}
    open_issues = sorted({n["issue"] for n in nodes if n["standing"] == "undecided"} |
                         {i for i in {n["issue"] for n in nodes}
                          if {"A", "B"} <= {n["side"] for n in nodes if n["issue"] == i and n["standing"] == "defensible" and n["kind"] == "opening"}})
    return {"nodes": nodes, "edges": edges,
            "defensible": sorted(n["id"] for n in nodes if n["standing"] == "defensible"),
            "defeated": sorted(n["id"] for n in nodes if n["standing"] == "defeated"),
            "undecided": sorted(n["id"] for n in nodes if n["standing"] == "undecided"),
            "challenges_conceded_by_the_other_side": sorted(conceded),
            "issues_with_material_disagreement": open_issues,
            "note": "Standing is computed from the recorded challenges and answers. It is not a finding and says nothing about legal correctness."}
