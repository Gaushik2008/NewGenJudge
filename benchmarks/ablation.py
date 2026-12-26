"""Controlled ablation: the same scenario through a single model with retrieval (baseline) and
through the adversarial pipeline at increasing depth, with the configured provider.

    NGJ_LLM_PROVIDER=ollama NGJ_LLM_MODEL=<model> uv run python benchmarks/ablation.py 01-freelance-payment baseline express
    uv run python benchmarks/ablation.py 01-freelance-payment baseline express standard comprehensive   # mock

Appends one row per run to benchmarks/results/ablation.jsonl. What is compared is countable:
references refused, findings with cited evidence and cited authority, abstentions, safeguards
applied, tokens and wall time. Whether the *reasoning* is better needs a lawyer to grade and is
not measured here.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("NGJ_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp(prefix='ngj-abl-')}/abl.db")
os.environ.setdefault("NGJ_MALWARE_SCAN", "false")
for p in ("packages", "apps/api", "apps/worker", "scripts"):
    sys.path.insert(0, p)

import demo
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select

from ngj.debate_engine.models import Argument, Proceeding, ProceedingEvent
from ngj.legal_engine.loader import load_packs
from ngj.orchestration.runner import advance
from ngj.precedent_engine.corpus import load_judgments
from ngj.shared.db import SessionLocal
from ngj_api.main import app

TAKES_A_SIDE = ("a_better_supported", "b_better_supported", "both_partially_supported")


COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()


def measure(session, p: Proceeding, wall: float) -> dict:
    st = p.state
    findings = (st.get("assessment") or {}).get("findings", [])
    args = list(session.scalars(select(Argument).where(Argument.proceeding_id == p.id)))
    calls = [e.payload for e in session.scalars(select(ProceedingEvent).where(
        ProceedingEvent.proceeding_id == p.id, ProceedingEvent.type == "agent.completed"))]
    rejected = st.get("rejected", [])
    kinds = lambda words: sum(1 for r in rejected for pr in r["problems"] if any(w in pr for w in words))
    return {
        "status": p.status, "error": p.error, "provider": p.provider, "model": p.model, "mode": st.get("mode"),
        "wall_seconds": round(wall, 1), "model_seconds": round(sum(c.get("seconds", 0) for c in calls), 1),
        "model_calls": len(calls), "tokens": p.tokens_used, "schema_repairs": sum(c.get("repairs", 0) for c in calls),
        "issues": len(st.get("issues", [])), "findings": len(findings),
        "findings_taking_a_side": sum(f["state"] in TAKES_A_SIDE for f in findings),
        "findings_abstaining": sum(f["state"] not in TAKES_A_SIDE for f in findings),
        "findings_citing_evidence": sum(bool(f["evidence_ids"]) for f in findings),
        "findings_citing_authority": sum(bool(f["statutes"] or f["judgments"]) for f in findings),
        "findings_changed_by_a_safeguard": sum(any(g.startswith(("changed", "withdrawn")) for g in f.get("guards", [])) for f in findings),
        "distinct_evidence_in_findings": len({i for f in findings for i in f["evidence_ids"]}),
        "arguments_stored": len(args), "arguments_downgraded": sum(a.verification == "downgraded" for a in args),
        "arguments_with_evidence": sum(bool(a.refs["evidence_ids"]) for a in args),
        "concessions": sum(a.outcome == "conceded" for a in args),
        # issue-level advocacy: what was asserted with support, what was not, and what the exchange produced
        "assertions_supported": sum((a.refs.get("support") or {}).get("classification") == "directly_supported" for a in args),
        "assertions_unsupported": sum((a.refs.get("support") or {}).get("classification") in ("insufficient_evidence", "contradicted") for a in args),
        "rebuttals_with_material": sum(a.kind == "rebuttal" and a.outcome in ("refuted", "partially_refuted") and
                                       bool(a.refs["evidence_ids"] or a.refs.get("statutes") or a.refs.get("judgments")) for a in args),
        "contradictions_found": len((st.get("facts") or {}).get("contradictions", [])) +
                                sum((a.refs.get("support") or {}).get("classification") == "contradicted" for a in args),
        "adverse_authorities_disclosed": sum(len(o.get("adverse_authorities", [])) for o in (st.get("openings") or {}).values()),
        "unanswered_challenges": len(st.get("unanswered_challenges", [])), "repetitions_dropped": st.get("repetitions_dropped", 0),
        "issues_unresolved": sum(f["state"] not in TAKES_A_SIDE for f in findings),
        "retrieval_issues": {s: r.get("issues", []) for s, r in (st.get("research") or {}).items()},
        "source_coverage": (st.get("report") or {}).get("source_coverage", {}).get("share"),
        "material_assertions": (st.get("report") or {}).get("source_coverage", {}).get("material_assertions"),
        "repairs": st.get("repairs"), "recovered_evidence_mentions": st.get("recovered_evidence_mentions", 0),
        "prompt_tokens": sum(c.get("prompt_tokens", 0) for c in calls), "completion_tokens": sum(c.get("completion_tokens", 0) for c in calls),
        "problems_logged": sum(len(r["problems"]) for r in rejected),
        "invented_dates_struck": kinds(["does not appear in the record"]),
        "references_refused": kinds(["not in the verified corpus", "does not exist or may not be cited"]),
        "support_flags": kinds(["support check", "does not appear to address"]),
        "states": {f["issue_id"]: f["state"] for f in findings},
        # citations to judgments in stored arguments and findings: how many, and how many carry a paragraph or page passage
        "judgment_citations": sum(len(a.refs.get("judgments", [])) for a in args) + sum(len(f["judgments"]) for f in findings),
        "judgment_citations_with_paragraph": sum(bool(j.get("paragraph")) for a in args for j in a.refs.get("judgments", [])) +
                                             sum(bool(j.get("paragraph")) for f in findings for j in f["judgments"]),
        "judgment_citations_with_page_passage": sum(bool(not j.get("paragraph") and j.get("scr_page")) for a in args for j in a.refs.get("judgments", [])) +
                                                sum(bool(not j.get("paragraph") and j.get("scr_page")) for f in findings for j in f["judgments"]),
        "statute_citations": sum(len(a.refs.get("statutes", [])) for a in args) + sum(len(f["statutes"]) for f in findings),
        "points_by_category_check": dict(__import__("collections").Counter(
            (a.refs.get("support") or {}).get("category_check", "tested as fact")[:6] for a in args)),
        "evidence_readings": dict(__import__("collections").Counter((a.refs.get("support") or {}).get("classification", "") for a in args)),
        "preliminary_states": {f["issue_id"]: f["state"] for f in (st.get("preliminary") or {}).get("findings", [])},
        "comparison": st.get("comparison"), "options": {k: v for k, v in (p.options or {}).items() if k not in ("skip_human",)},
    }


def main() -> None:
    scenario, modes = sys.argv[1], sys.argv[2:]
    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as s:
        load_packs(s)
        load_judgments(s)
    client = TestClient(app)
    out = Path("benchmarks/results/ablation.jsonl")
    for mode in modes:
        cid, _ = demo.build(client, json.loads(Path(f"benchmarks/demos/{scenario}.json").read_text()))
        with SessionLocal() as s:
            p = Proceeding(case_id=cid, kind="trial", options={"skip_human": True, "mode": mode})
            s.add(p)
            s.commit()
            started = time.time()
            p = advance(s, p.id)
            row = {"scenario": scenario, "arm": mode, "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "commit": COMMIT,
                   **measure(s, p, time.time() - started)}
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps({k: row[k] for k in ("arm", "status", "model", "wall_seconds", "model_calls", "tokens",
                                              "findings_taking_a_side", "findings_citing_evidence", "arguments_stored",
                                              "problems_logged", "states")}))


if __name__ == "__main__":
    main()
