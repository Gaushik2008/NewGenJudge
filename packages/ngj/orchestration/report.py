"""Assessment report: one dict (the JSON export), rendered to Markdown, HTML and PDF."""
import hashlib
import html
import json
from pathlib import Path

from sqlalchemy import select

from ngj.agents.contexts import apply_mask, name_mask
from ngj.cases.models import now
from ngj.debate_engine import levels
from ngj.evidence_engine.models import Evidence
from ngj.jurisdiction_engine.rules import RULES_VERSION
from ngj.legal_engine.loader import LEGAL_DATA
from ngj.resolution.models import CaseCalculation

DISCLAIMER = ("AI-assisted, non-binding assessment. NewGenJudge is not a court, gives no legal advice and issues no "
              "orders. Have this reviewed by a qualified Indian legal professional before relying on it.")
STATE_TEXT = {
    "a_better_supported": "Party A's position is better supported", "b_better_supported": "Party B's position is better supported",
    "both_partially_supported": "Both positions are partly supported", "insufficient_evidence": "Insufficient evidence (no view taken)",
    "legal_uncertainty": "Material legal uncertainty (no view taken)", "jurisdictional_uncertainty": "Jurisdictional uncertainty (no view taken)",
    "settlement_may_be_appropriate": "Voluntary settlement may be appropriate", "legal_review_required": "Qualified legal review required",
    "outside_scope": "Outside supported scope",
}


def report_hash(report: dict) -> str:
    body = {k: v for k, v in report.items() if k != "integrity"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()


def _lock_digest(name: str) -> str | None:
    path = LEGAL_DATA / "manifests" / name
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def source_coverage(args: list[dict]) -> dict:
    """Share of material assertions that carry validated support.

    Denominator: every stored argument except a rebuttal that concedes or accepts the other side's
    point (those assert nothing). Numerator: arguments with at least one evidence reference that
    passed the support check (not "support not shown") or at least one verified statute or judgment.
    """
    material = [a for a in args if a.get("outcome") not in ("conceded", "accepted")]

    def ok(a):
        r = a["refs"]
        return bool((r["evidence_ids"] and r.get("support", {}).get("level") != "not_shown") or r["statutes"] or r["judgments"])

    kinds = {}
    for a in material:
        k = kinds.setdefault(a["kind"], {"assertions": 0, "supported": 0})
        k["assertions"] += 1
        k["supported"] += ok(a)
    n, m = len(material), sum(ok(a) for a in material)
    return {"material_assertions": n, "with_validated_support": m, "share": round(m / n, 3) if n else None, "by_kind": kinds,
            "unsupported_refs": [a["ref"] for a in material if not ok(a)],
            "definition": "Supported = an evidence reference that passed the support check, or a verified statute or judgment. "
                          "Unsupported points are kept, labelled as allegations or inferences, and never treated as established."}


def build(c) -> dict:
    st, case, mask = c.state, c.case, name_mask(c.case)
    view = c.view("neutral")
    excluded = set(c.opt.get("exclude_evidence", []))
    evidence = [{"id": e.id, "side": e.side, "title": apply_mask(e.title, mask), "kind": e.kind, "sha256": e.sha256,
                 "media_type": e.media_type, "other_side_stance": e.other_side_stance or "not stated",
                 "scan_status": e.scan_status, "limitations": e.extracted.get("indicators", []),
                 "excluded_in_this_scenario": e.id in excluded}
                for e in c.session.scalars(select(Evidence).where(Evidence.case_id == case.id, Evidence.disclosed.is_(True)))]
    packs = [st.get("research", {}).get("A"), st.get("research", {}).get("B"), st.get("judge_research")]
    statutes, judgments = {}, {}
    for pack in filter(None, packs):
        statutes |= {(s["act_key"], s["number"]): s for s in pack["statutes"]}
        judgments |= {j["key"]: j for j in pack["judgments"]}
    args = c.arguments()
    findings = st.get("assessment", {}).get("findings", [])
    report = {
        "title": "NewGenJudge assessment report", "disclaimer": DISCLAIMER, "labels": st.get("labels", []),
        "generated_at": now().isoformat(timespec="seconds") + "Z",
        "case": {"id": case.id, "title": view.case["title"], "category": case.category, "state": case.state,
                 "dispute_date": view.case["dispute_date"], "amount_claimed": view.case["amount_claimed"]},
        "proceeding": {"id": c.p.id, "kind": c.p.kind, "parent_id": c.p.parent_id,
                       "hypothetical": {"excluded_evidence": sorted(excluded), "assumed_facts": c.opt.get("assumed_facts", [])}
                       if c.p.kind == "what_if" else None},
        "scope": {"status": case.scope_status, "reasons": case.scope_reasons},
        "jurisdiction": st.get("jurisdiction"), "constitutional": st.get("constitutional"),
        "submissions": [{"side": s["side"], "statement": s["text"], "relief_sought": s["relief_sought"]} for s in view.statements],
        "mode": st.get("mode", "comprehensive"), "timeline": st.get("timeline"),
        "facts": st.get("facts"), "evidence": evidence, "issues": st.get("issues", []),
        "law": {"statutes": sorted(statutes.values(), key=lambda s: (s["act_key"], s["number"])),
                "judgments": sorted(judgments.values(), key=lambda j: j["decision_date"]),
                "note": "Statute text is copied from India Code. Judgments are Supreme Court reports. Retrieval "
                        "finds candidates; whether an authority truly governs this dispute needs a lawyer's review."},
        "advocates": {s: {**st.get("openings", {}).get(s, {}), "closing": st.get("closings", {}).get(s),
                          "arguments": [a for a in args if a["side"] == s]} for s in "AB"},
        "source_coverage": source_coverage(args), "repairs": st.get("repairs"),
        "citation_levels": {
            "statutes": levels.summarise([x["levels"] for a in args for x in a["refs"]["statutes"] if "levels" in x]),
            "judgments": levels.summarise([x["levels"] for a in args for x in a["refs"]["judgments"] if "levels" in x]),
            "note": "Five separate questions per citation. 'Supports' is a lexical screen and 'applicable' means nothing known "
                    "rules it out; neither is a legal opinion. Only 'professionally reviewed' involves a person."},
        "recovered_evidence_mentions": st.get("recovered_evidence_mentions", 0),
        "cross_examination": st.get("questions", []),
        "argument_graph": st.get("argument_graph"),
        "debate": {"rounds": st.get("round", 0), "ended": st.get("debate_ended"),
                   "unanswered_challenges": st.get("unanswered_challenges", []),
                   "repetitions_dropped": st.get("repetitions_dropped", 0)},
        "reverse_trial": st.get("reverse_trial"), "assessment": st.get("assessment"),
        "assessment_history": st.get("assessment_history", []),
        "preliminary_assessment": st.get("preliminary"), "preliminary_vs_final": st.get("comparison"), "stress_test": st.get("stress_test"),
        "review": st.get("review"), "bias_audit": st.get("bias_audit"),
        "calculations": [r.data for r in c.session.scalars(select(CaseCalculation).where(CaseCalculation.case_id == case.id))],
        "rejected_references": st.get("rejected", []),
        "remaining_uncertainty": sorted({u for f in findings for u in f.get("unresolved", [])}
                                        | set(st.get("jurisdiction", {}).get("flags", []))),
        "settlement": "Settlement is voluntary. Proposals are recorded only when both parties approve them.",
        "reconsideration": "Either party may ask for internal reconsideration on stated grounds (wrong facts, missed "
                           "evidence, wrong law, unfairness, arithmetic, new evidence). It is not a judicial appeal.",
        "provenance": {"provider": c.p.provider, "model": c.p.model, "mock": c.llm.is_mock, "tokens_used": c.p.tokens_used,
                       "usage_by_agent": st.get("usage", {}),
                       "legal_corpus": {"statutes_lock_sha256": _lock_digest("statutes.lock.json"),
                                        "judgments_lock_sha256": _lock_digest("judgments.lock.json"),
                                        "jurisdiction_rules_version": RULES_VERSION}},
    }
    report["integrity"] = {"sha256": report_hash(report), "covers": "every field of this report except 'integrity'"}
    return report


# ---- rendering ----------------------------------------------------------------------------------
def _cites(r: dict) -> str:
    parts = []
    if r.get("evidence_ids"):
        parts.append("evidence " + ", ".join(f"#{i}" for i in r["evidence_ids"]))
    if r.get("statutes"):
        parts.append("law " + ", ".join(f"{s['act_key']} s.{s['number']}" for s in r["statutes"]))
    if r.get("judgments"):
        parts.append("cases " + ", ".join(j["key"] + (f" (SCR p.{j['scr_page']})" if j.get("scr_page") else "") for j in r["judgments"]))
    return f" [{'; '.join(parts)}]" if parts else ""


def to_markdown(r: dict) -> str:
    out = [f"# {r['title']}", "", f"> **{r['disclaimer']}**", ""]
    out += [f"> **{label}**\n" for label in r["labels"]]
    c = r["case"]
    out += ["## 1. Case reference", f"- Case: {c['title']} (`{c['id']}`)", f"- Proceeding: `{r['proceeding']['id']}` ({r['proceeding']['kind']})",
            f"- Generated: {r['generated_at']}", ""]
    if r["proceeding"]["hypothetical"]:
        h = r["proceeding"]["hypothetical"]
        out += [f"- **Hypothetical scenario.** Evidence excluded: {h['excluded_evidence'] or 'none'}. Assumed: {'; '.join(h['assumed_facts']) or 'nothing'}", ""]
    out += ["## 2. Scope and jurisdiction", f"- Scope: {r['scope']['status']} ({c['category']}). " + " ".join(r["scope"]["reasons"])]
    j = r["jurisdiction"] or {}
    for f in j.get("forums", []):
        refs = ", ".join(f"{p['act_title']} s.{p['number']}" for p in f["provisions"])
        out.append(f"- Possible forum: **{f['forum']}**. {f['why']} ({refs})" + (f" Check: {f['check']}" if f["check"] else ""))
    for lim in j.get("limitation", []):
        out.append(f"- Limitation: {lim['rule']}: **{lim['status']}**" + (f" (last day {lim['last_day']})" if lim.get("last_day") else "") + f". {lim['assumption']}")
    out += ["", "## 3. Party submissions"] + [f"- **Party {s['side']}** (allegation): {s['statement']}" + (f" Relief sought: {s['relief_sought']}" if s["relief_sought"] else "") for s in r["submissions"]]
    facts = r["facts"] or {"facts": [], "chronology": [], "contradictions": [], "missing_evidence": []}
    out += ["", "## 4. Chronology"] + ([f"- {x['date']}: {x['snippet']} (evidence #{x['evidence_id']})" for x in facts["chronology"]] or ["- No dated material."])
    tl = r.get("timeline") or {}
    out += [f"- Unclear date: evidence #{x['evidence_id']} writes {x['raw']!r} ({x['problem'].replace('_', ' ')})" for x in tl.get("ambiguous", [])]
    out += [f"- Date contradiction: {x}" for x in tl.get("contradictions", [])]
    out += ["", "## 5. Admitted facts"] + ([f"- {f['statement']}{_cites(f)}" for f in facts["facts"] if f["status"] == "admitted"] or ["- None recorded as admitted."])
    out += ["", "## 6. Disputed and alleged facts"] + ([f"- ({f['status']}) {f['statement']}{_cites(f)}" for f in facts["facts"] if f["status"] != "admitted"] or ["- None."])
    out += [f"- Contradiction: {x}" for x in facts["contradictions"]] + [f"- Missing: {x}" for x in facts["missing_evidence"]]
    out += ["", "## 7. Evidence inventory and limitations", "| # | From | Title | Kind | Other side | SHA-256 |", "|---|---|---|---|---|---|"]
    out += [f"| {e['id']} | Party {e['side']} | {e['title']} | {e['kind']} | {e['other_side_stance']} | `{e['sha256'][:16]}…` |" for e in r["evidence"]]
    out += [f"- Evidence #{e['id']}: {lim}" for e in r["evidence"] for lim in e["limitations"]]
    out += ["- A hash shows a file is unchanged since upload. It does not show the contents are true or admissible.", ""]
    out += ["## 8. Legal issues"] + [f"- **{i['id']}**: {i['question']}" for i in r["issues"]]
    out += ["", "## 9. Law retrieved", r["law"]["note"], ""]
    out += [f"- {s['act_title']}, s. {s['number']}: {s['title']} ({s['source_url']})" for s in r["law"]["statutes"]]
    for jd in r["law"]["judgments"]:
        a = jd["authority"]
        out.append(f"- *{jd['title']}* {jd['citation']} ({jd['neutral_citation']}), bench of {jd['bench_strength'] or 'unknown strength'}: "
                   f"**{a['status']}**. {a['basis']} " + " ".join(a["flags"]))
    for side in "AB":
        adv = r["advocates"][side]
        out += ["", f"## 10{'ab'['AB'.index(side)]}. Advocate {side}", f"Position: {adv.get('position', 'n/a')}", f"Resolution sought: {adv.get('requested_resolution', 'n/a')}"]
        out += [f"- Own weakness acknowledged: {w}" for w in adv.get("known_weaknesses", [])]
        for a in adv["arguments"]:
            tail = f" → answers {a['responds_to']}" if a["responds_to"] else ""
            tail += f" ({a['ground']})" if a["ground"] else ""
            tail += f" — **{a['outcome']}**" if a["outcome"] else ""
            out.append(f"- `{a['ref']}` {a['kind']}, {a['issue_id']}, basis {a['basis']}{tail}: {a['claim']}{_cites(a['refs'])}")
        if adv.get("closing"):
            out.append(f"Closing: {adv['closing']['summary']}")
            out += [f"- Conceded: {x}" for x in adv["closing"]["concessions"]]
    out += ["", "## 11. Cross-examination"] + ([f"- To Party {q['to_side']}: {q['question']} — " + (f"Answer: {q['answer']}" if q["answer"] else "Not answered; no answer was assumed.") for q in r["cross_examination"]] or ["- No questions were needed."])
    d = r["debate"]
    out += ["", "## 12. Debate", f"- Rounds: {d['rounds']}. Ended because: {(d['ended'] or {}).get('reason', 'n/a')}."]
    rt = r["reverse_trial"]
    out += ["", "## 13. ReverseTrial"]
    if rt:
        for side, x in rt["by_side"].items():
            out.append(f"- Party {side}'s case re-prepared by {x['prepared_by']}: used only in reversal: {x['used_only_in_reversal']}")
        out.append(f"- Escalated to the judge: {'yes' if rt['escalated_to_judge'] else 'no'}. {rt['note']}")
    else:
        out.append("- Not run in this proceeding.")
    a = r["assessment"] or {"findings": [], "recommendation": "", "version": 0, "by": ""}
    out += ["", f"## 14. Issue-by-issue assessment (version {a['version']}, {a['by']})"]
    for f in a["findings"]:
        out += [f"### {f['issue_id']}: {STATE_TEXT[f['state']]}", f"{f['reasoning']}{_cites(f)}"]
        out += [f"- Burden: {f['burden']}"] if f.get("burden") else []
        out += [f"- Unresolved: {u}" for u in f.get("unresolved", [])] + [f"- Safeguard applied: {g}" for g in f.get("guards", [])]
    if r.get("preliminary_vs_final"):     # judge-first (experimental): what was thought before argument, and what changed
        out += ["", "### Preliminary assessment (made before any argument; not authoritative) against the final assessment"]
        out += [f"- {x['issue_id']}: preliminary **{STATE_TEXT[x['preliminary']]}**, final **{STATE_TEXT[x.get('final_after_comparison', x['final'])]}**. "
                f"{x['explanation']}" for x in r["preliminary_vs_final"]]
    out += ["", "## 15. Calculations"] + ([f"- **{x['name']}** = {x['result']} ({x['formula']}; inputs {x['inputs']}). {x['note']}" for x in r["calculations"]] or ["- None requested."])
    stt = r["stress_test"]
    out += ["", "## 16. Argument stress test"] + ([f"- {i['issue_id']}: **{i['verdict']}**. Counter: {i['strongest_counter']}" for i in stt["items"]] if stt else ["- Not run."])
    rv = r["review"]
    out += ["", "## 17. Independent review"] + ([f"- Outcome: **{rv['outcome']}**. " + " ".join(rv["reasons"]), f"- {rv['note']}"] if rv else ["- Not run."])
    b = r["bias_audit"]
    out += ["", "## 18. Bias audit"]
    if b:
        out += [f"- {'PASS' if x['passed'] else 'FLAG'}: {x['check']} ({x['detail']})" for x in b["procedural_checks"]]
        if b["label_swap"]:
            out.append(f"- Label-swap test: inconsistent on {b['label_swap']['inconsistent'] or 'no issues'}. {b['label_swap']['explanation']}")
        out.append(f"- {b['note']}")
    out += ["", "## 19. Non-binding recommendation", a["recommendation"] or "None.", "", "## 20. Settlement", r["settlement"]]
    out += ["", "## 21. Remaining uncertainty"] + ([f"- {u}" for u in r["remaining_uncertainty"]] or ["- None recorded."])
    out += ["", "## 22. References the system refused"] + ([f"- {x['agent']}: {'; '.join(x['problems'])}" for x in r["rejected_references"]] or ["- None."])
    p = r["provenance"]
    out += ["", "## 23. Reconsideration", r["reconsideration"], "", "## 24. Provenance",
            f"- Provider: {p['provider']}; model: {p['model']}; mock: {p['mock']}; tokens: {p['tokens_used']}",
            f"- Statute corpus lock: `{p['legal_corpus']['statutes_lock_sha256']}`", f"- Judgment corpus lock: `{p['legal_corpus']['judgments_lock_sha256']}`",
            f"- Jurisdiction rules: {p['legal_corpus']['jurisdiction_rules_version']}", f"- Report integrity hash (SHA-256): `{r['integrity']['sha256']}`", ""]
    return "\n".join(out)


def to_html(r: dict) -> str:
    body, in_list, in_table = [], False, False

    def close():
        nonlocal in_list, in_table
        if in_list:
            body.append("</ul>")
        if in_table:
            body.append("</table>")
        in_list = in_table = False

    def inline(t: str) -> str:
        import re
        t = html.escape(t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        return re.sub(r"`(.+?)`", r"<code>\1</code>", t)

    for line in to_markdown(r).splitlines():
        if line.startswith("|"):
            cells = [x.strip() for x in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-"):
                continue
            if not in_table:
                close()
                body.append("<table>")
                in_table = True
            body.append("<tr>" + "".join(f"<td>{inline(x)}</td>" for x in cells) + "</tr>")
        elif line.startswith("- "):
            if not in_list:
                close()
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{inline(line[2:])}</li>")
        else:
            close()
            if line.startswith("### "):
                body.append(f"<h3>{inline(line[4:])}</h3>")
            elif line.startswith("## "):
                body.append(f"<h2>{inline(line[3:])}</h2>")
            elif line.startswith("# "):
                body.append(f"<h1>{inline(line[2:])}</h1>")
            elif line.startswith("> "):
                body.append(f"<p class='notice'>{inline(line[2:])}</p>")
            elif line.strip():
                body.append(f"<p>{inline(line)}</p>")
    close()
    css = ("body{font:14px/1.5 Georgia,serif;max-width:820px;margin:2rem auto;color:#1a1a1a}h1,h2,h3{font-family:Georgia,serif}"
           "h2{border-bottom:1px solid #999;margin-top:1.6em}.notice{border:1px solid #7a1f1f;padding:.6em .8em;color:#7a1f1f}"
           "table{border-collapse:collapse;width:100%}td{border:1px solid #bbb;padding:3px 6px;font-size:12px}"
           "code{font-size:12px}@media print{body{margin:0}}")
    return f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{html.escape(r['title'])}</title><style>{css}</style></head><body>{''.join(body)}</body></html>"


_FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"]


def to_pdf(r: dict) -> bytes:
    from fpdf import FPDF
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    font = next((f for f in _FONTS if Path(f).exists()), None)
    if font:
        pdf.add_font("body", "", font)
        bold = font.replace("DejaVuSans.ttf", "DejaVuSans-Bold.ttf")
        pdf.add_font("body", "B", bold if Path(bold).exists() else font)
        family, clean = "body", lambda t: t
    else:  # core fonts are Latin-1 only
        family, clean = "Helvetica", lambda t: t.replace("₹", "Rs ").encode("latin-1", "replace").decode("latin-1")
    for line in to_markdown(r).splitlines():
        text = clean(line.replace("**", "").replace("`", ""))
        pdf.set_x(pdf.l_margin)
        if line.startswith("# "):
            pdf.set_font(family, "B", 16)
            pdf.multi_cell(0, 8, text[2:])
        elif line.startswith("## "):
            pdf.ln(2)
            pdf.set_font(family, "B", 12)
            pdf.multi_cell(0, 7, text[3:])
        elif line.startswith("### "):
            pdf.set_font(family, "B", 10)
            pdf.multi_cell(0, 6, text[4:])
        elif text.strip():
            pdf.set_font(family, "", 9)
            pdf.multi_cell(0, 4.6, text.lstrip("> ").replace("|", " | "))
    return bytes(pdf.output())
