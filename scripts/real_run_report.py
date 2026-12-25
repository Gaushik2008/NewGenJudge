"""Summarise recorded proceedings from one or more databases into docs/REAL_MODEL_RUN.md.

    uv run python scripts/real_run_report.py var/demo-real.db [more.db ...]

Reads only what the runs recorded (events, arguments, checkpoint). Nothing is re-run or filled in.
"""
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

REQUIRED = [("Advocate A executed", lambda a, st, ag: ag.get("AdvocateA", 0) > 0),
            ("Advocate B executed", lambda a, st, ag: ag.get("AdvocateB", 0) > 0),
            ("Independent retrieval for each advocate and for the judge", lambda a, st, ag: {"A", "B"} <= set(st.get("research", {})) and "judge_research" in st),
            ("Opening arguments stored for both sides", lambda a, st, ag: {x["side"] for x in a if x["kind"] == "opening" and x["stage"] == "openings"} == {"A", "B"}),
            ("Challenges stored", lambda a, st, ag: any(x["kind"] == "challenge" for x in a)),
            ("Rebuttals stored", lambda a, st, ag: any(x["kind"] == "rebuttal" for x in a)),
            ("Cross-examination questions generated", lambda a, st, ag: "questions" in st),
            ("ReverseTrial", lambda a, st, ag: bool(st.get("reverse_trial"))),
            ("NeutralJudge assessment", lambda a, st, ag: bool(st.get("assessment"))),
            ("BiasGuard audit", lambda a, st, ag: bool(st.get("bias_audit"))),
            ("Independent review", lambda a, st, ag: bool(st.get("review"))),
            ("Final report with integrity hash", lambda a, st, ag: bool(st.get("report", {}).get("integrity")))]


def describe(path: str) -> list[str]:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    out = []
    for p in db.execute("select * from proceedings order by created_at"):
        st = json.loads(p["state"] or "{}")
        opts = json.loads(p["options"] or "{}")
        events = [dict(e) | {"payload": json.loads(e["payload"])} for e in db.execute(
            "select * from proceeding_events where proceeding_id=? order by id", (p["id"],))]
        args = [dict(a) | {"refs": json.loads(a["refs"])} for a in db.execute("select * from arguments where proceeding_id=? order by id", (p["id"],))]
        calls = [e for e in events if e["type"] == "agent.completed"]
        by_agent = defaultdict(lambda: {"calls": 0, "tokens": 0, "seconds": 0.0, "repairs": None})
        for c in calls:
            a = by_agent[c["payload"]["agent"]]
            a["calls"] += 1
            a["tokens"] += c["payload"].get("tokens", 0)
            a["seconds"] += c["payload"].get("seconds", 0)
            if "repairs" in c["payload"]:
                a["repairs"] = (a["repairs"] or 0) + c["payload"]["repairs"]
        stage_times, open_at = {}, {}
        for e in events:
            if e["type"] == "stage.started":
                open_at[e["payload"]["stage"]] = e["at"]
            elif e["type"] == "stage.completed" and e["payload"]["stage"] in open_at:
                from datetime import datetime
                dt = (datetime.fromisoformat(e["at"]) - datetime.fromisoformat(open_at.pop(e["payload"]["stage"]))).total_seconds()
                stage_times[e["payload"]["stage"]] = stage_times.get(e["payload"]["stage"], 0) + dt
        rejected = st.get("rejected", [])
        problems = Counter()
        for r in rejected:
            for pr in r["problems"]:
                kind = ("date not in the record" if "does not appear in the record" in pr else
                        "evidence basis without evidence → allegation" if "evidence basis without citable evidence" in pr else
                        "cited evidence does not address the claim" if "does not appear to address the claim" in pr else
                        "support check flag" if pr.startswith("support check") else
                        "authority not in the corpus" if "not in the verified corpus" in pr else
                        "evidence id not citable" if "may not be cited" in pr else
                        "legal conclusion without authority → inference" if "legal conclusion" in pr else
                        "judgment page reference dropped" if "page" in pr else "other")
                problems[kind] += 1
        ag = {k: v["calls"] for k, v in by_agent.items()}
        wall = (events[-1]["at"], events[0]["at"]) if events else (None, None)
        from datetime import datetime
        wall_s = (datetime.fromisoformat(wall[0]) - datetime.fromisoformat(wall[1])).total_seconds() if events else 0
        out += [f"## {Path(path).name}: {p['kind']} proceeding `{p['id'][:8]}`", "",
                f"- Provider `{p['provider']}`, model `{p['model']}`, mode `{st.get('mode', opts.get('mode', 'comprehensive'))}`",
                f"- Final status: **{p['status']}** at stage `{p['stage']}`" + (f"; error: {p['error']}" if p["error"] else ""),
                f"- Wall time from first to last event: {wall_s / 60:.1f} minutes; time inside model calls: {sum(c['payload'].get('seconds', 0) for c in calls) / 60:.1f} minutes",
                f"- Model calls: {len(calls)}; tokens: {p['tokens_used']}", "",
                "| Agent | Calls | Tokens | Seconds | Schema repairs |", "|---|---:|---:|---:|---:|"]
        out += [f"| {k} | {v['calls']} | {v['tokens']} | {v['seconds']:.0f} | {'not recorded' if v['repairs'] is None else v['repairs']} |"
                for k, v in sorted(by_agent.items())]
        out += ["", "| Stage | Seconds |", "|---|---:|"] + [f"| {k} | {v:.0f} |" for k, v in stage_times.items()]
        out += ["", "| Required element | In this run |", "|---|---|"]
        out += [f"| {name} | {'yes' if check(args, st, ag) else 'no'} |" for name, check in REQUIRED]
        kinds = Counter((a["side"], a["kind"]) for a in args if a["stage"] != "reverse")
        out += ["", "Arguments stored: " + ", ".join(f"{s} {k} {n}" for (s, k), n in sorted(kinds.items())) + ".",
                (f"Arguments downgraded by checks: {sum(a['verification'] == 'downgraded' for a in args)} of {len(args)}. "
                f"Conceded in rebuttal: {sum(a['outcome'] == 'conceded' for a in args)}."),
                f"Debate: {st.get('round', 0)} round(s); ended because: {(st.get('debate_ended') or {}).get('reason', 'n/a')}.", "",
                "Validation problems logged (" + str(sum(problems.values())) + "): " +
                ("; ".join(f"{k}: {n}" for k, n in problems.most_common()) or "none") + "."]
        findings = (st.get("assessment") or {}).get("findings", [])
        if findings:
            out += ["", "| Issue | Final state | Evidence cited | Authority cited | Safeguards applied |", "|---|---|---|---|---|"]
            out += [f"| {f['issue_id']} | {f['state']} | {f['evidence_ids']} | {len(f['statutes']) + len(f['judgments'])} | {'; '.join(f.get('guards', [])) or 'none'} |" for f in findings]
        swap = (st.get("bias_audit") or {}).get("label_swap")
        if swap:
            out += ["", f"Label-swap test: inconsistent on {swap['inconsistent'] or 'no issues'} of {len(swap['issues'])} compared."]
        if st.get("review"):
            out += [f"Independent review outcome: {st['review']['outcome']}."]
        rt = st.get("reverse_trial")
        if rt:
            out += [f"ReverseTrial: escalated to the judge: {'yes' if rt['escalated_to_judge'] else 'no'}; used only in reversal: "
                    + json.dumps({s: r['used_only_in_reversal'] for s, r in rt['by_side'].items()})]
        unresolved = sorted({u for f in findings for u in f.get("unresolved", [])})
        out += ["", "Unresolved, as recorded: " + ("; ".join(unresolved)[:900] or "none recorded") + ".", ""]
    return out


def main() -> None:
    lines = ["# Real-model proceedings: what actually ran", "",
             ("Written by `scripts/real_run_report.py` from the recorded events, arguments and checkpoints of each run. "
             "No figure here is estimated and no failed step was replaced by mock output. \"Not recorded\" means the run "
             "was started before that counter existed."), ""]
    for path in sys.argv[1:]:
        lines += describe(path)
    Path("docs/REAL_MODEL_RUN.md").write_text("\n".join(lines))
    print("\n".join(lines)[:3500])


if __name__ == "__main__":
    main()
