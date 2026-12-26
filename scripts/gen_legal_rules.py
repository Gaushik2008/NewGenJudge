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
for f in sorted(Path("legal_data/rules").glob("*.json")):
    lib = json.loads(f.read_text())
    out += [f"## {lib['library']}, version {lib['version']} (`{f.name}`)", "", lib["status"], ""]
    for r in lib["rules"]:
        out += [f"### {r['id']} v{r['version']}: {r['title']}", "",
                f"- Jurisdiction: {r['jurisdiction']}. Effective from: {r['effective_from']}.",
                "- Provisions: " + ", ".join(f"{p['act_key']} s. {p['number']}" for p in r["provisions"]) + f". Source: {r['source']}.",
                f"- Verification: {r['verification_status']}. Legal review: **{r['legal_review_status']}**.",
                "- Chosen when the dispute's own words include: " + (", ".join(r["causes"]) or "nothing more specific (general template)") + ".", "",
                "| Id | Condition | Burden |", "|---|---|---|"]
        out += [f"| {x['id']} | {x['text']} | {x['burden']} |" for x in r["elements"] + r["defences"]]
        out += ["", f"Remedy condition: {r['remedy']}.", "", "Not formalised, always left unresolved: " + "; ".join(r.get("not_formalised", [])) + ".", ""]
Path("docs/LEGAL_RULES.md").write_text("\n".join(out))
