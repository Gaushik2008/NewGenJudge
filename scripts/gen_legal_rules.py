"""Write docs/LEGAL_RULES.md from legal_data/rules/*.json.   uv run python scripts/gen_legal_rules.py"""
import json
from pathlib import Path

out = ["# Legal rule templates", "",
       "Written by `scripts/gen_legal_rules.py` from `legal_data/rules/`; do not edit by hand.", "",
       ("**Every template here is provisional.** They were drafted by the system's authors from the text of the cited provisions. "
       "No lawyer has reviewed any of them, and none is authoritative law. They are used only by the experimental symbolic mode, "
       "whose output is reviewed by an independent model and labelled as resting on an unreviewed template."), "",
       ("Statuses a condition can take: established, not established, disputed, unknown, inapplicable. A burden that is not "
       "discharged is never treated as evidence for the other side."), ""]
libs = sorted((json.loads(f.read_text()) | {"file": f.name} for f in Path("legal_data/rules").glob("civil-rules-*.json")), key=lambda x: -x["version"])
out += ["Earlier library versions are kept in `legal_data/rules/` for the runs made with them: " +
        ", ".join(f"version {x['version']} (`{x['file']}`)" for x in libs[1:]) + ".", ""]
lib = libs[0]
out += [f"## {lib['library']}, version {lib['version']} (`{lib['file']}`)", "", lib["status"], "", f"Changes: {lib.get('changes', '')}", ""]
for r in lib["rules"]:
    out += [f"### {r['id']} v{r['version']}: {r['title']}", "",
            f"- Jurisdiction: {r['jurisdiction']}. Effective from: {r['effective_from']}. Depends on: {', '.join(r['dependencies']) or 'nothing'}.",
            "- Provisions: " + ", ".join(f"{p['act_key']} s. {p['number']}" for p in r["provisions"]) + f". Source: {r['source']}.",
            f"- Verification: {r['verification_status']}. Legal review: **{r['legal_review_status']}**."]
    if r.get("cause_of_action"):
        out += ["- Cause of action, chosen when the dispute's own words include: " + (", ".join(r["cause_of_action"]["keywords"]) or "nothing more specific (general template)") +
                (f"; only in {', '.join(r['cause_of_action']['states'])}" if r["cause_of_action"]["states"] else "") + "."]
    out += ["", "| Id | Condition | Burden |", "|---|---|---|"]
    out += [f"| {x['id']} | {x['text']} | {x['burden']} |" for x in [*r.get("any_of", []), *r.get("answers", []), *r.get("elements", []), *r.get("defences", [])]]
    if r.get("any_of"):
        out += ["", "The claimant must show at least one of these. " + " ".join(r["notes"])]
    if r.get("remedy"):
        out += ["", f"Remedy eligibility: {r['remedy']['eligibility']}. Remedy calculation: {r['remedy']['calculation']}.", "", "Procedural conditions (not evaluated): " + " ".join(r["procedural"])]
    out += ["", "Not formalised, always left unresolved: " + "; ".join(r.get("not_formalised", [])) + ".", ""]
Path("docs/LEGAL_RULES.md").write_text("\n".join(out))
