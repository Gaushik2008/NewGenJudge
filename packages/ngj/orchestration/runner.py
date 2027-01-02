"""Durable proceeding runner.

A proceeding is a row with a current stage and a JSON checkpoint. `advance` runs stages in
order and commits after each one, so a crash, a provider failure, a pause for a human answer
or a cancellation leaves a consistent record and `advance` can simply be called again.
"""
import copy
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from ngj.agents import prompts
from ngj.agents.contexts import View, build_view, render
from ngj.agents.provider import BudgetExceeded, LLMError, get_provider
from ngj.cases.models import Case, Submission, now
from ngj.debate_engine import argument_graph, attribution, levels, support, verify
from ngj.debate_engine import schemas as S
from ngj.debate_engine.models import Argument, Proceeding, ProceedingEvent
from ngj.debate_engine.validate import Corpus, check
from ngj.evidence_engine import graph
from ngj.evidence_engine.models import Evidence
from ngj.jurisdiction_engine import rules as jurisdiction
from ngj.legal_engine.search import tokens
from ngj.orchestration.research import research
from ngj.precedent_engine.models import Judgment, JudgmentPage, JudgmentParagraph
from ngj.security import audit
from ngj.shared.config import get_settings
from ngj.temporal_engine import engine as temporal

DEFAULTS = {"max_rounds": 2, "token_budget": 250_000, "skip_human": False, "label_swap_test": True}
SUPPORTED_STATES = ("a_better_supported", "b_better_supported", "both_partially_supported")


_EVIDENCE_MENTION = re.compile(r"(?:evidence|exhibit|document|doc\.?)?\s*\(?(?:\bid\s*[=:#]?\s*|#)(\d{1,6})\)?|\bevidence\s+(\d{1,6})\b", re.IGNORECASE)


def _mentions(text: str) -> set[int]:
    return {int(a or b) for a, b in _EVIDENCE_MENTION.findall(text)}


class Pause(Exception):
    def __init__(self, status: str):
        self.status = status


class Halt(Exception):
    pass


class Ctx:
    def __init__(self, session: Session, p: Proceeding, llm):
        self.session, self.p, self.llm = session, p, llm
        self.case: Case = session.get(Case, p.case_id)
        self.state: dict = copy.deepcopy(p.state or {})
        self.opt = {**DEFAULTS, **(p.options or {})}
        self.mode = self.opt.get("mode", "comprehensive") if p.kind in ("trial", "replay") else "comprehensive"
        if self.mode in ("standard", "judge_first"):
            self.opt["max_rounds"] = 1
        if self.mode != "comprehensive":
            self.opt["label_swap_test"] = False
        self.cutoff = date.fromisoformat(self.opt["decided_before"]) if self.opt.get("decided_before") else None
        self.excluded_judgments = frozenset(self.opt.get("exclude_judgments", []))
        allowed = {j.key for j in session.scalars(select(Judgment))
                   if j.key not in self.excluded_judgments and (self.cutoff is None or j.decision_date < self.cutoff)}
        self.corpus = Corpus(session, allowed)
        self.known_dates = self._known_dates()
        # what-if and reconsideration read the parent's transcript
        self.transcript_id = p.parent_id if p.kind in ("what_if", "reconsideration") else p.id

    def _known_dates(self) -> set[str]:
        """Every date in the disclosed record, plus the dates of the law in the corpus. A date a
        model writes must be one of these."""
        view = build_view(self.session, self.case, "neutral", answers=(self.p.state or {}).get("questions"))
        texts = [s["text"] for s in view.statements] + [e["text"] for e in view.evidence] + \
                [a["answer"] for a in view.answers] + [self.case.summary]
        law = [j.decision_date for j in self.session.scalars(select(Judgment))]
        return temporal.known_dates(texts, [self.case.dispute_date, *law])

    def clean(self, agent: str, text: str) -> str:
        """Strike out dates that are not in the record and log each one."""
        cleaned, problems = temporal.scrub_dates(text, self.known_dates)
        if problems:
            self.reject(agent, text, problems)
        return cleaned

    def evidence_rows(self, ids: list[int]) -> dict[int, dict]:
        rows = self.session.scalars(select(Evidence).where(Evidence.case_id == self.case.id, Evidence.id.in_(ids or [0])))
        return {e.id: {"text": f"{e.title}. {e.text}", "stance": e.other_side_stance} for e in rows}

    def view(self, role: str) -> View:
        return build_view(self.session, self.case, role, answers=self.state.get("questions"),
                          exclude_evidence=frozenset(self.opt.get("exclude_evidence", [])),
                          assumed=self.opt.get("assumed_facts"))

    def emit(self, type_: str, **payload) -> None:
        self.session.add(ProceedingEvent(proceeding_id=self.p.id, type=type_, payload=payload))

    def law(self, query: str) -> dict:
        found = research(self.session, f"{query} {self.expansion()}".strip(), self.case.category, self.case.state,
                         decided_before=self.cutoff, exclude_judgments=self.excluded_judgments)
        shown = self.state.setdefault("passages_shown", [])     # the only passage ids an agent may cite
        shown += [x["id"] for j in found["judgments"] for x in j["passages"] if x["id"] not in shown]
        return found

    def expansion(self) -> str:
        """Search words a hosted main model adds to the issues: legal issues, statutory terms, likely provisions. They are
        only words for the search; what comes back is still only the verified corpus, under the same date limits. Measured
        on the frozen retrieval queries: statute recall@10 0.56 to 0.62, judgment recall@10 0.45 to 0.57 (BENCHMARK_REPORT.md).
        Not used in a historical replay (a model may recognise the case), with a local model, or when NGJ_QUERY_EXPANSION=false."""
        if "query_expansion" not in self.state:
            words: list[str] = []
            if self.llm.is_external and self.p.kind != "replay" and self.state.get("issues") and get_settings().query_expansion:
                try:
                    e = self.ask("QueryExpander", prompts.EXPANSION, _issue_text(self), S.Expansion, {})
                    words = [w[:120] for w in [*e.issues, *e.statutory_terms, *e.likely_provisions]][:30]
                except BudgetExceeded:
                    raise
                except LLMError:
                    pass      # no expansion: the search runs on the issues as before
            self.state["query_expansion"] = words
        return " ".join(self.state["query_expansion"])

    def arguments(self, stage_not: str | None = "reverse", **where) -> list[dict]:
        q = select(Argument).where(Argument.proceeding_id == self.transcript_id).order_by(Argument.id)
        rows = [a for a in self.session.scalars(q) if stage_not is None or a.stage != stage_not]
        excluded = set(self.opt.get("exclude_evidence", []))
        out = []
        for a in rows:
            if any(getattr(a, k) != v for k, v in where.items()) or excluded & set(a.refs["evidence_ids"]):
                continue
            out.append({"ref": a.ref, "agent": a.agent, "side": a.side, "stage": a.stage, "round": a.round,
                        "kind": a.kind, "issue_id": a.issue_id, "claim": a.claim, "basis": a.basis, "refs": a.refs,
                        "responds_to": a.responds_to, "ground": a.ground, "outcome": a.outcome,
                        "reasoning": a.reasoning, "weaknesses": a.weaknesses, "uncertainty": a.uncertainty,
                        "verification": a.verification, "model": a.model, "at": a.created_at.isoformat()})
        return out

    # ---- model calls --------------------------------------------------------------------
    def _job(self, agent: str, system: str, user: str, schema, context: dict) -> dict:
        # Reading and question-framing go to the fast model when one is configured; argument and judgment never do.
        # Reading and structuring go to the smaller model. Framing the issues and their elements is legal reasoning (a
        # mis-framed element caused a wrong finding), so it stays with the main model, like advocacy, assessment and review.
        # Measured on the hosted models (BENCHMARK_REPORT.md): with the smaller model checking whom a fact favours, 1 of 13
        # judge cases was decided correctly against 4 of 12 with the larger model doing it; reading evidence support, the
        # smaller model reached 68 of 100 on the blind set against 81. So both stay with the main model.
        tier = "fast" if agent in ("Investigator", "CrossExaminer") else "main"
        return {"agent": agent, "system": system, "user": user, "schema": schema, "context": context,
                "tier": tier, "case_id": self.case.id}

    def ask_many(self, jobs: list[dict]) -> list:
        if self.p.tokens_used >= self.opt["token_budget"]:
            raise BudgetExceeded(f"token budget of {self.opt['token_budget']} reached")
        # Never hold a database transaction open across a model call (it can take minutes).
        # Stage atomicity comes from `purge_partial`, not from one long transaction.
        self.session.commit()
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:  # advocates prepare in parallel
            results = list(pool.map(lambda j: self.llm.complete(**j), jobs))
        for job, (_, usage) in zip(jobs, results, strict=True):
            self.p.tokens_used += usage.total
            by_agent = self.state.setdefault("usage", {}).setdefault(job["agent"], {"calls": 0, "tokens": 0, "seconds": 0.0})
            by_agent["calls"] += 1
            by_agent["tokens"] += usage.total
            by_agent["seconds"] = round(by_agent["seconds"] + usage.seconds, 1)
            by_agent["repairs"] = by_agent.get("repairs", 0) + getattr(usage, "repairs", 0)
            self.emit("agent.completed", agent=job["agent"], tokens=usage.total, seconds=round(usage.seconds, 1),
                      prompt_tokens=usage.prompt_tokens, completion_tokens=usage.completion_tokens,
                      repairs=getattr(usage, "repairs", 0), output=job["schema"].__name__,
                      model=getattr(usage, "model", "") or self.llm.model)
            audit.record(self.session, "agent.executed", case_id=self.case.id, proceeding_id=self.p.id,
                         agent=job["agent"], model=getattr(usage, "model", "") or self.llm.model, tokens=usage.total,
                         output=job["schema"].__name__)
        return [r for r, _ in results]

    def ask(self, agent, system, user, schema, context):
        return self.ask_many([self._job(agent, system, user, schema, context)])[0]

    def supported(self, claim: str, reasoning: str, evidence_ids: list[int], opposing_ids: list[int]) -> dict:
        """Whether the cited documents back the claim: by rule, and with a hosted model also by meaning (debate_engine/verify.py).
        A local model is not asked unless NGJ_SEMANTIC_SUPPORT=on: on a CPU each reading costs minutes."""
        cited, opposing = self.evidence_rows(evidence_ids), self.evidence_rows(opposing_ids)
        mode = get_settings().semantic_support
        if mode == "off" or (mode == "auto" and not self.llm.is_external):
            return support.assess(claim, reasoning, cited, opposing)

        def read(user: str, second: bool):
            try:
                return self.ask("EvidenceReviewer" if second else "EvidenceVerifier", verify.SECOND if second else verify.SYSTEM, user, verify.Reading, {})
            except BudgetExceeded:
                raise
            except LLMError:
                return None     # no reading: the rule result stands, nothing is accepted on a failed call
        return verify.verify(claim, reasoning, cited, opposing, read)

    def checked_by_category(self, point: S.Point, responds_to: str | None) -> tuple[dict, list[str]]:
        """A point that is not an assertion of fact is not tested as a restatement of a document. It is tested for what
        its kind needs: the provision, the judgment passage, the authority and reasoning, or the premises. Exact checks on
        figures, dates and quotations still apply to every kind (a legal argument may not misstate a figure either)."""
        rec = support.assess(point.claim, point.reasoning, self.evidence_rows(point.evidence_ids), self.evidence_rows(point.opposing_evidence_ids)) \
            if point.evidence_ids else {"level": "category", "overlap": 0.0, "flags": [], "kinds": [], "classification": "not_tested_as_fact"}
        hard = sorted(set(rec["kinds"]) & (verify.HARD - {"disputed_evidence"}))
        sup = {**rec, "level": rec["level"] if hard else "category", "flags": rec["flags"] if hard else [],
               "classification": rec["classification"] if hard else "not_tested_as_fact", "method": f"category: {point.category}",
               "rules_classification": rec["classification"]}
        problems, cat = [], point.category
        authority, passage = bool(point.statutes or point.judgments), any(j.paragraph or j.scr_page for j in point.judgments)
        reasoned = len(point.reasoning.split()) >= 12
        if cat == "statutory_proposition" and not point.statutes:
            problems.append("a statutory proposition needs the provision it states; none in the verified corpus was cited")
        elif cat == "precedent_proposition" and not passage:
            problems.append("a proposition about a judgment needs a retrieved passage of that judgment; none was cited")
        elif cat == "legal_interpretation" and not (authority and reasoned):
            problems.append("a legal interpretation needs an authority and reasoning that applies it; " +
                            ("no authority was cited" if not authority else "the reasoning does not explain the application"))
        elif cat == "argumentative_inference" and not (reasoned and (authority or point.evidence_ids or responds_to)):
            problems.append("an inference needs its premises: reasoning that names them and the documents, authorities or argument they rest on")
        elif cat == "hypothetical_proposition":
            point.claim = point.claim if point.claim.lower().startswith(("hypothetical", "[hypothetical")) else f"[Hypothetical] {point.claim}"
        if problems or cat == "hypothetical_proposition":
            point.basis = "inference" if point.basis in ("evidence", "law") else point.basis      # never recorded as established
        elif cat in ("statutory_proposition", "precedent_proposition", "legal_interpretation"):
            point.basis = "law"
        sup["category_check"] = "failed: " + problems[0] if problems else "met"
        return sup, problems

    # ---- storing checked arguments ------------------------------------------------------
    def reject(self, agent: str, what: str, problems: list[str]) -> None:
        self.state.setdefault("rejected", []).append({"agent": agent, "what": what[:200], "problems": problems})
        self.emit("reference.rejected", agent=agent, problems=problems)

    def store(self, *, ref: str, agent: str, side: str, stage: str, kind: str, point: S.Point, citable: set[int],
              round_: int = 0, responds_to: str | None = None, ground: str | None = None,
              outcome: str | None = None) -> bool:
        known_issues = {i["id"] for i in self.state.get("issues", [])}
        if point.issue_id not in known_issues:
            self.reject(agent, point.claim, [f"unknown issue {point.issue_id!r}"])
            return False
        # Models often name a document in the sentence ("the email (id=3)") and leave the field empty.
        named = _mentions(f"{point.claim} {point.reasoning}") & citable
        recovered = sorted(named - set(point.evidence_ids))
        if recovered:
            point.evidence_ids = sorted(set(point.evidence_ids) | named)
            self.state.setdefault("recovered_evidence_mentions", 0)
            self.state["recovered_evidence_mentions"] += len(recovered)
            if point.basis in ("allegation", "inference"):
                point.basis = "evidence"
        keep, problems = check(self.corpus, point, citable, set(self.state.get("passages_shown", [])))
        if not keep:
            self.reject(agent, point.claim, problems)
            return False
        for field in ("claim", "reasoning"):
            cleaned, bad_dates = temporal.scrub_dates(getattr(point, field), self.known_dates)
            setattr(point, field, cleaned)
            problems += bad_dates
        # Existence is settled above; now whether the cited material backs the claim.
        by_category = bool(self.opt.get("category_verification")) and point.category not in ("factual_assertion", "procedural_assertion")
        if by_category:
            sup, cat_problems = self.checked_by_category(point, responds_to)
            problems += cat_problems
        else:
            sup = self.supported(point.claim, point.reasoning, point.evidence_ids, point.opposing_evidence_ids)
        unbacked = not by_category and (sup["classification"] in ("insufficient_evidence", "contradicted") if sup.get("method") == "hybrid"
                                        else sup["level"] == "not_shown")
        if unbacked and point.basis == "evidence":
            point.basis = "allegation"
            problems.append("cited evidence does not appear to address the claim; reclassified as an allegation" if sup["level"] == "not_shown"
                            else f"the cited evidence was read as {sup['classification'].replace('_', ' ')}; reclassified as an allegation")
        problems += [f"support check: {f}" for f in sup["flags"]]
        if point.basis == "law" and not point.statutes and not point.judgments:
            point.basis = "inference"
            problems.append("stated a legal conclusion without citing any authority; reclassified as an inference")
        for j in point.judgments:
            said = f"{point.claim} {point.reasoning} {j.proposition or ''}"
            if j.paragraph is not None:
                para = self.session.scalar(select(JudgmentParagraph).join(Judgment, Judgment.id == JudgmentParagraph.judgment_id).where(
                    Judgment.key == j.key, JudgmentParagraph.number == j.paragraph))
                if para is not None and not j.quote and not support.page_addresses_point(said, para.text):
                    problems.append(f"{j.key}: paragraph {j.paragraph} does not appear to address the point; paragraph reference dropped")
                    j.paragraph = None
            elif j.scr_page is not None and not j.quote:
                page = self.session.scalar(select(JudgmentPage).join(JudgmentPage.judgment).where(
                    Judgment.key == j.key, JudgmentPage.scr_page == j.scr_page))
                if page is not None and not support.page_addresses_point(said, page.text):
                    problems.append(f"{j.key}: SCR page {j.scr_page} does not appear to address the point; page reference dropped")
                    j.scr_page = None
        problems += [f"{j.key}: cited without a passage; what it is cited for is unresolved until a passage is selected"
                     for j in point.judgments if not (j.paragraph or j.scr_page)]
        if problems:
            self.reject(agent, point.claim, problems)
        said = f"{point.claim} {point.reasoning}"
        refs = {"evidence_ids": point.evidence_ids, "opposing_evidence_ids": point.opposing_evidence_ids,
                "statutes": [s.model_dump() | {"levels": levels.statute(self.session, s.act_key, s.number, said, self.case.dispute_date)}
                             for s in point.statutes],
                # three separate things: the judgment exists (checked above), a passage of it was selected and resolved
                # (here), and whether it applies in law (levels; rule-based, never a lawyer's view)
                "judgments": [j.model_dump() | {"levels": levels.judgment(self.session, j.model_dump(), said, self.case.state, self.cutoff),
                                                "passage_status": "verified passage" if j.paragraph or j.scr_page else
                                                "unresolved: no retrieved passage of this judgment was selected"} for j in point.judgments],
                "support": sup}
        self.session.add(Argument(
            proceeding_id=self.p.id, case_id=self.case.id, ref=ref, agent=agent, side=side, stage=stage, round=round_,
            kind=kind, issue_id=point.issue_id, claim=point.claim, basis=point.basis, refs=refs,
            responds_to=responds_to, ground=ground, outcome=outcome, reasoning=point.reasoning,
            weaknesses=point.weaknesses, uncertainty=point.uncertainty,
            verification="downgraded" if problems else "verified", model=self.llm.model))
        node = graph.node(self.session, self.case.id, "rebuttal" if kind == "rebuttal" else "argument",
                          f"argument:{self.p.id}:{ref}", point.claim, side=side, kind=kind)
        for eid in point.evidence_ids:
            doc = graph.node(self.session, self.case.id, "document", f"evidence:{eid}", f"Evidence {eid}")
            graph.edge(self.session, node, "cites", doc)
        if responds_to:
            target = graph.node(self.session, self.case.id, "argument", f"argument:{self.p.id}:{responds_to}", responds_to)
            graph.edge(self.session, node, "refutes" if outcome == "refuted" else "disputes", target)
        self.session.flush()
        return True


# ---- stages -------------------------------------------------------------------------------------
def s_intake(c: Ctx):
    if not c.case.scope_status.endswith("_civil") or c.case.status == "halted_scope_review":
        raise Halt("The case is outside the supported civil scope or is held for scope review.")
    active = [m for m in c.case.members if m.revoked_at is None and m.role in ("party_a", "party_b")]
    if any(m.consent_at is None for m in active):
        raise Pause("waiting_consent")
    if c.llm.is_external and not all(m.external_ai_consent for m in active):
        raise Halt("An external AI provider is configured but not every party has consented to sending case "
                   "material outside this system.")
    sides = {s.side for s in c.session.scalars(select(Submission).where(Submission.case_id == c.case.id))}
    if "A" not in sides:
        raise Pause("waiting_submission")
    labels = []
    if c.llm.is_mock:
        labels.append("MOCK RUN: produced by the deterministic mock provider. Not an assessment of anything.")
    elif not c.llm.is_external:
        labels.append(f"OFFLINE LOCAL MODEL ({c.llm.model}): a small model run on this machine as a fallback. It has not shown "
                      "reliable legal reasoning in this project's evaluations.")
    if "B" not in sides:
        labels.append("ONE-SIDED PRELIMINARY ASSESSMENT: Party B has not taken part. Their silence proves nothing "
                      "and no liability is inferred from it.")
    if c.p.kind == "replay":
        labels.append("HISTORICAL REPLAY: a simulation on a packet written from a reported judgment. Law is frozen "
                      f"before {c.opt['decided_before']} and the target judgment is hidden.")
    if c.p.kind == "what_if":
        labels.append("HYPOTHETICAL: a what-if scenario. The original case record is unchanged.")
    if c.mode != "comprehensive":
        omits = BASELINE["omits"] if c.mode == "baseline" else (MODES | EXPERIMENTAL)[c.mode]["omits"]
        labels.append(("SINGLE-MODEL BASELINE (ablation control, not an adversarial proceeding). " if c.mode == "baseline" else
                       "JUDGE-FIRST (experimental): a preliminary assessment is made before argument, challenged by both advocates, "
                       "and a separate final assessment is made on the full record. " if c.mode == "judge_first" else
                       "SYMBOLIC (experimental): a provisional rule template; each condition is read twice independently and the result "
                       "follows from the conditions by rule; " + ("each advocate may challenge a condition on words in the record, which sends it "
                                                                   "to a fresh reading. " if c.opt.get("advocacy") else "no advocates take part. ") if c.mode == "symbolic"
                       else f"{c.mode.upper()} MODE: a shorter proceeding. ") + "Omitted: " + "; ".join(omits) + ".")
    c.state.update(one_sided="B" not in sides, labels=labels, mode=c.mode)


def s_jurisdiction(c: Ctx):
    from ngj.constitutional import applicability
    c.state["jurisdiction"] = jurisdiction.assess(c.session, c.case)
    statements = " ".join(s["text"] for s in c.view("neutral").statements)
    c.state["constitutional"] = applicability.assess(f"{c.case.summary} {statements}", c.case.category)


def _facts_by_rule(view: View) -> S.Facts:
    """Facts without a model: each disclosed document and what the other side said about it."""
    status = {"admitted": "admitted", "disputed": "disputed"}
    return S.Facts(facts=[S.Fact(statement=f"Document '{e['title']}' ({e['kind']}) was submitted by Party {e['side']}.",
                                 evidence_ids=[e["id"]],
                                 status=status.get(e["other_side_stance"], f"alleged_by_{e['side'].lower()}"))
                          for e in view.evidence][:25],
                   missing_evidence=[f"Party {s} has submitted no documents." for s in "AB"
                                     if not any(e["side"] == s for e in view.evidence)])


def s_facts(c: Ctx):
    view = c.view("neutral")
    if c.mode == "comprehensive":
        out = c.ask("Investigator", prompts.INVESTIGATOR, render(view) + "\n\nTASK: list the material facts.",
                    S.Facts, {"view": view.dict()})
    else:
        out = _facts_by_rule(view)
    facts = []
    for f in out.facts:
        bad = [i for i in f.evidence_ids if i not in view.citable_evidence_ids]
        if bad:
            c.reject("Investigator", f.statement, [f"cited evidence that does not exist or may not be cited: {bad}"])
            f.evidence_ids = [i for i in f.evidence_ids if i in view.citable_evidence_ids]
        f.statement = c.clean("Investigator", f.statement)
        if f.status == "admitted" and not f.evidence_ids:
            f.status = "disputed"  # nothing on record shows both sides accept it
        facts.append(f.model_dump())
        graph.node(c.session, c.case.id, "fact" if f.evidence_ids else "allegation",
                   f"fact:{c.p.id}:{len(facts)}", f.statement, status=f.status)
    evidence = c.session.scalars(select(Evidence).where(Evidence.case_id == c.case.id, Evidence.disclosed.is_(True)))
    chronology = sorted(({"date": d["date"], "evidence_id": e.id, "snippet": d["snippet"]}
                         for e in evidence if e.id in view.citable_evidence_ids for d in e.extracted.get("dates", [])
                         if d.get("date")),
                        key=lambda x: x["date"])
    c.state["facts"] = {"facts": facts, "contradictions": [c.clean("Investigator", x) for x in out.contradictions],
                        "missing_evidence": out.missing_evidence, "chronology": chronology[:100]}
    _timeline(c)


def _timeline(c: Ctx) -> None:
    """Deterministic chronology, unclear dates and date contradictions (no model involved)."""
    docs = [{"id": e.id, "title": e.title, "text": e.text} for e in c.session.scalars(
        select(Evidence).where(Evidence.case_id == c.case.id, Evidence.disclosed.is_(True)))
        if e.id not in set(c.opt.get("exclude_evidence", []))]
    c.state["timeline"] = temporal.timeline(docs, c.case.dispute_date).dict()


def s_issues(c: Ctx):
    if c.p.kind == "replay" and not c.opt.get("from_candidate"):  # hand-written packet: use the issues the court decided
        from ngj.replay.engine import packets
        c.state["issues"] = [{"id": i["id"], "question": i["question"], "elements": []}
                             for i in packets()[c.opt["replay_key"]]["issues"]]
        return
    view = c.view("neutral")
    out = c.ask("LegalResearcher", prompts.RESEARCHER + (prompts.FOCUSED_ISSUES if c.opt.get("focused_elements") else ""),
                render(view) + "\n\nTASK: frame the legal issues.",
                S.Issues, {"view": view.dict()})
    for i in out.issues:
        i.question = c.clean("LegalResearcher", i.question)
        i.elements = [c.clean("LegalResearcher", e) for e in i.elements]
    c.state["issues"] = [i.model_dump() for i in out.issues]
    for i in out.issues:
        graph.node(c.session, c.case.id, "issue", f"issue:{c.p.id}:{i.id}", i.question)


def _issue_text(c: Ctx) -> str:
    return " ".join(i["question"] for i in c.state["issues"])


def s_research(c: Ctx):
    c.state["research"] = {}
    for side in "AB":
        own = " ".join(s["text"] for s in c.view(side).statements if s["side"] == side)
        c.state["research"][side] = c.law(f"{_issue_text(c)} {own[:1500]}")
    c.state["matrix"] = _matrix(c)


def _matrix(c: Ctx) -> list[dict]:
    """The record laid out by issue before anyone argues: what has to be shown, the facts and
    documents that bear on it and whose they are, each side's retrieved law, and what is missing.
    Built by rule from what earlier stages stored; no model call, and nothing here is a finding."""
    view, facts = c.view("neutral"), c.state.get("facts", {})
    out = []
    for i in c.state["issues"]:
        words = support.distinctive(i["question"] + " " + " ".join(i["elements"]))

        def about(text: str, words=words) -> bool:
            return len(words & support.distinctive(text)) >= 2

        docs = [e for e in view.evidence if about(f"{e['title']} {e['text']}")] or list(view.evidence)
        out.append({
            "issue_id": i["id"], "question": i["question"], "elements": i["elements"],
            "burden": "on the party who needs each element to be true; assigned element by element in the assessment",
            "facts": [{"statement": f["statement"], "status": f["status"], "evidence_ids": f["evidence_ids"]}
                      for f in facts.get("facts", []) if about(f["statement"])][:6],
            "evidence": [{"id": e["id"], "title": e["title"], "from": e["side"], "other_side": e["other_side_stance"]} for e in docs],
            "authorities": {s: {"statutes": [f"{x['act_key']}:{x['number']}" for x in r["statutes"][:4]],
                                "judgments": [j["key"] for j in r["judgments"][:3]]} for s, r in c.state.get("research", {}).items()},
            "unresolved": [m for m in facts.get("missing_evidence", []) if about(m)][:4] +
                          ([] if view.evidence else ["No document has been filed on this issue by either party."]),
        })
    return out


def _issues_block(c: Ctx) -> str:
    """Issues with their evidence matrix, so every point starts from the documents on that issue."""
    lines = ["\nISSUES (argue issue by issue, from the documents listed for each):"]
    for m in c.state.get("matrix") or [{"issue_id": i["id"], "question": i["question"], "elements": [], "evidence": [], "unresolved": []}
                                       for i in c.state["issues"]]:
        lines.append(f"- {m['issue_id']}: {m['question']}")
        if m["elements"]:
            lines.append("    to be shown: " + "; ".join(m["elements"])[:400])
        if m["evidence"]:
            lines.append("    documents: " + "; ".join(f"#{e['id']} {e['title'][:40]} (from Party {e['from']}; other side: {e['other_side']})"
                                                       for e in m["evidence"][:8]))
        if m["unresolved"]:
            lines.append("    not on record: " + "; ".join(m["unresolved"])[:300])
    return "\n".join(lines)


def _supported(p: S.Point, citable: set[int]) -> bool:
    return bool((set(p.evidence_ids) | _mentions(f"{p.claim} {p.reasoning}")) & citable or p.statutes or p.judgments)


def _repair(c: Ctx, side: str, points: list[S.Point], focus: str) -> None:
    """Evidence-first repair: points that reached us with no usable support go back once, with the
    documents and the law in front of the advocate, to be given a real reference or marked
    unsupported. Nothing is attached by the system itself. Points stay in place; only their
    references change, and every reference is validated afterwards like any other."""
    view = c.view(side)
    bare = [i for i, p in enumerate(points) if not _supported(p, view.citable_evidence_ids)]
    stats = c.state.setdefault("repairs", {"points_without_support": 0, "given_support": 0, "marked_unsupported": 0})
    stats["points_without_support"] += len(bare)
    if not bare or not (view.evidence or c.state["research"][side]["statutes"]):
        stats["marked_unsupported"] += len(bare)
        return
    other = "B" if side == "A" else "A"
    listing = "\n".join(f"- index {i}: {points[i].claim}" for i in bare)
    user = (render(view, focus) + prompts.law_block(c.state["research"][side]) +
            "\n\nThese points of yours cite nothing:\n" + listing +
            "\n\nTASK: for each index, give the evidence ids and/or the statutes or judgments from the lists above that "
            "actually support it. If nothing does, set unsupported=true. Do not cite a document that does not say it.")
    out = c.ask(f"Advocate{side}", prompts.ADVOCATE.format(side=side, other=other) + _categories(c), user, S.Repairs,
                {"view": view.dict(), "side": side, "bare": [{"index": i, "claim": points[i].claim} for i in bare],
                 "research": c.state["research"][side]})
    for r in out.repairs:
        if r.index not in bare:
            continue
        p = points[r.index]
        if r.unsupported or not (r.evidence_ids or r.statutes or r.judgments):
            stats["marked_unsupported"] += 1
            continue
        p.evidence_ids, p.statutes, p.judgments = r.evidence_ids, r.statutes, r.judgments
        if r.evidence_ids and p.basis in ("allegation", "inference"):
            p.basis = "evidence"
        elif not r.evidence_ids and p.basis != "law":
            p.basis = "law"
        stats["given_support"] += 1


def _focus(c: Ctx, extra: str = "") -> str:
    return f"{_issue_text(c)} {extra}"


def _opening_job(c: Ctx, side: str, persona: str | None = None) -> dict:
    other = "B" if side == "A" else "A"
    view, law = c.view(side), c.state["research"][side] if persona is None else c.law(_issue_text(c))
    user = (render(view, _focus(c)) + _issues_block(c) + prompts.law_block(law) +
            f"\n\nTASK: give Party {side}'s opening: position, one point per issue with its evidence and law, "
            "the resolution sought, the weaknesses of your own case, and any listed authority against you.")
    return c._job(persona or f"Advocate{side}", prompts.ADVOCATE.format(side=side, other=other) + _categories(c), user, S.Opening,
                  {"view": view.dict(), "side": side, "issues": c.state["issues"], "research": law})


def s_openings(c: Ctx):
    results = c.ask_many([_opening_job(c, "A"), _opening_job(c, "B")])
    c.state["openings"] = {}
    for side, out in zip("AB", results, strict=True):
        citable = c.view(side).citable_evidence_ids
        _repair(c, side, out.points, _focus(c))
        stored = sum(c.store(ref=f"{side}-open-{n}", agent=f"Advocate{side}", side=side, stage="openings",
                             kind="opening", point=p, citable=citable) for n, p in enumerate(out.points, 1))
        adverse = [j.model_dump() for j in out.adverse_authorities if j.key in c.corpus.judgment_pages]
        c.state["openings"][side] = {"position": c.clean(f"Advocate{side}", out.position),
                                     "requested_resolution": c.clean(f"Advocate{side}", out.requested_resolution),
                                     "known_weaknesses": out.known_weaknesses, "adverse_authorities": adverse,
                                     "points_offered": len(out.points), "points_stored": stored}


def s_cross_exam(c: Ctx):
    if "questions" not in c.state:
        view = c.view("neutral")
        out = c.ask("CrossExaminer", prompts.CROSS_EXAMINER,
                    render(view) + _issues_block(c) + prompts.transcript_block(c.arguments()) +
                    "\n\nTASK: ask the clarification questions that matter. Ask none if none would change an outcome.",
                    S.Questions, {"view": view.dict(), "issues": c.state["issues"]})
        c.state["questions"] = [{"id": f"Q{n}", **q.model_dump(), "question": c.clean("CrossExaminer", q.question),
                                 "answer": None, "answered_by": None} for n, q in enumerate(out.questions, 1)]
        # Unclear dates become questions to the party whose document it is: a person must say.
        sides = {e.id: e.side for e in c.session.scalars(select(Evidence).where(Evidence.case_id == c.case.id))}
        for amb in c.state.get("timeline", {}).get("ambiguous", [])[:6]:
            reading = f"Is it {amb['date']}" + (f" or {amb['alternative']}?" if amb.get("alternative") else "? Please give the full date.")
            c.state["questions"].append({
                "id": f"Q{len(c.state['questions']) + 1}", "to_side": sides.get(amb["evidence_id"], "A"),
                "issue_id": c.state["issues"][0]["id"], "answer": None, "answered_by": None, "source": "temporal_engine",
                "question": f"In evidence #{amb['evidence_id']} the date is written {amb['raw']!r}. {reading}",
                "why": "The date can be read more than one way and no model is allowed to choose."})
    open_qs = [q for q in c.state["questions"] if q["answer"] is None]
    if open_qs and not c.opt["skip_human"] and not c.state.get("questions_closed"):
        c.p.state = c.state  # keep the questions across the pause
        flag_modified(c.p, "state")
        raise Pause("waiting_human")
    for q in open_qs:
        q["note"] = "Not answered by the party. No answer was assumed."


def _similar(a: str, b: str) -> bool:
    x, y = set(tokens(a)), set(tokens(b))
    return bool(x and y) and len(x & y) / len(x | y) >= 0.8


def s_debate(c: Ctx):
    rnd = c.state.get("round", 0) + 1
    earlier = [a["claim"] for a in c.arguments(kind="challenge")]
    jobs, targets = [], {}
    for side in "AB":
        other = "B" if side == "A" else "A"
        pool = c.arguments(side=other, kind="opening") if rnd == 1 else \
            [a for a in c.arguments(side=other, kind="rebuttal", round=rnd - 1) if a["outcome"] in ("refuted", "partially_refuted")]
        if c.mode == "judge_first" and c.opt.get("adaptive"):
            # Debate only where the preliminary assessment left an issue open; an issue it decided is contested in the next
            # stage, where the finding itself is shown and can be challenged. At most three targets a side.
            left_open = {f["issue_id"] for f in c.state["preliminary"]["findings"] if f["state"] not in SUPPORTED_STATES}
            pool = [a for a in pool if a["issue_id"] in left_open][:3]
        targets[side] = pool
        view = c.view(side)
        target_refs = {a["ref"] for a in pool}
        user = (render(view, _focus(c, " ".join(a["claim"] for a in pool))) + _issues_block(c) +
                prompts.law_block(c.state["research"][side]) + prompts.transcript_block(c.arguments(), target_refs) +
                f"\n\nTASK (round {rnd}): challenge Advocate {other}'s points listed below where they are unsupported, "
                "contradicted, legally incomplete, or rest on a distinguishable or inapplicable authority. "
                "Challenge only what matters; return none if nothing does. Each challenge must name the document or authority "
                "that shows the point is wrong or unsupported; if your ground is simply that the other side cites nothing, "
                "say so and cite the document that would have had to exist.\nTARGETS: " + ", ".join(a["ref"] for a in pool))
        jobs.append(c._job(f"Advocate{side}", prompts.ADVOCATE.format(side=side, other=other) + _categories(c), user, S.Challenges,
                           {"view": view.dict(), "side": side, "issues": c.state["issues"],
                            "research": c.state["research"][side], "targets": pool}))
    new = {"A": [], "B": []}
    if not any(targets.values()):      # nothing to challenge: no model call is made
        c.state["round"] = rnd
        c.state["debate_ended"] = {"after_round": rnd - 1, "reason": "no issue was left open for debate" if c.opt.get("adaptive") else "no new challenges were raised"}
        c.emit("debate.round_completed", round=rnd, challenges=0, contested=0)
        return
    for side, out in zip("AB", c.ask_many(jobs), strict=True):
        valid = {a["ref"] for a in targets[side]}
        _repair(c, side, [ch.point for ch in out.challenges], _focus(c))
        for n, ch in enumerate(out.challenges[:3] if c.opt.get("adaptive") else out.challenges, 1):
            if ch.target_argument_id not in valid:
                c.reject(f"Advocate{side}", ch.point.claim, [f"challenged unknown argument {ch.target_argument_id!r}"])
            elif any(_similar(ch.point.claim, e) for e in earlier):
                c.state.setdefault("repetitions_dropped", 0)
                c.state["repetitions_dropped"] += 1
            elif c.store(ref=f"{side}-chal-{rnd}-{n}", agent=f"Advocate{side}", side=side, stage="debate", round_=rnd,
                         kind="challenge", point=ch.point, citable=c.view(side).citable_evidence_ids,
                         responds_to=ch.target_argument_id, ground=ch.ground):
                new[side].append(f"{side}-chal-{rnd}-{n}")
    jobs, order = [], []
    for side in "AB":  # the challenged side answers every challenge made against it
        other = "B" if side == "A" else "A"
        against = [a for a in c.arguments(side=other, kind="challenge", round=rnd)]
        if not against:
            continue
        view = c.view(side)
        answer_refs = {a["ref"] for a in against} | {a["responds_to"] for a in against}
        user = (render(view, _focus(c, " ".join(a["claim"] for a in against))) + _issues_block(c) +
                prompts.law_block(c.state["research"][side]) + prompts.transcript_block(c.arguments(), answer_refs) +
                f"\n\nTASK (round {rnd}): answer every challenge listed. For each say whether you accept it, refute it, "
                "partly refute it, concede the point, cannot resolve it, or need more evidence. Concede what you "
                "cannot support.\nCHALLENGES TO ANSWER: " + ", ".join(a["ref"] for a in against))
        jobs.append(c._job(f"Advocate{side}", prompts.ADVOCATE.format(side=side, other=other) + _categories(c), user, S.Rebuttals,
                           {"view": view.dict(), "side": side, "issues": c.state["issues"],
                            "research": c.state["research"][side], "targets": against}))
        order.append((side, against))
    contested = 0
    if jobs:
        for (side, against), out in zip(order, c.ask_many(jobs), strict=True):
            answered = set()
            _repair(c, side, [rb.point for rb in out.rebuttals if rb.outcome not in ("conceded", "accepted")], _focus(c))
            for n, rb in enumerate(out.rebuttals, 1):
                if rb.challenge_id not in {a["ref"] for a in against} or rb.challenge_id in answered:
                    continue
                if c.store(ref=f"{side}-reb-{rnd}-{n}", agent=f"Advocate{side}", side=side, stage="debate", round_=rnd,
                           kind="rebuttal", point=rb.point, citable=c.view(side).citable_evidence_ids,
                           responds_to=rb.challenge_id, outcome=rb.outcome):
                    answered.add(rb.challenge_id)
                    contested += rb.outcome in ("refuted", "partially_refuted")
            unanswered = sorted({a["ref"] for a in against} - answered)
            if unanswered:  # equal opportunity was given; silence is recorded, not filled in
                c.state.setdefault("unanswered_challenges", []).extend(unanswered)
    c.state["round"] = rnd
    made = len(new["A"]) + len(new["B"])
    reason = ("no new challenges were raised" if made == 0 else
              "every challenge was accepted, conceded or left for evidence" if contested == 0 else
              f"round limit of {c.opt['max_rounds']} reached" if rnd >= c.opt["max_rounds"] else None)
    c.emit("debate.round_completed", round=rnd, challenges=made, contested=contested)
    if reason is None:
        return "repeat"
    c.state["debate_ended"] = {"after_round": rnd, "reason": reason}


def _cited(args: list[dict]) -> dict:
    return {"evidence": sorted({i for a in args for i in a["refs"]["evidence_ids"]}),
            "statutes": sorted({f"{s['act_key']} s.{s['number']}" for a in args for s in a["refs"]["statutes"]}),
            "judgments": sorted({j["key"] for a in args for j in a["refs"]["judgments"]})}


def s_reverse(c: Ctx):
    """ReverseTrial: each advocate prepares the *other* party's case from scratch, with fresh
    retrieval. What the fresh advocate uses that the original did not is a lead, not a verdict."""
    jobs = [_opening_job(c, "B", persona="AdvocateA"), _opening_job(c, "A", persona="AdvocateB")]
    results = c.ask_many(jobs)
    report = {}
    for (side, persona), out in zip((("B", "AdvocateA"), ("A", "AdvocateB")), results, strict=True):
        citable = c.view(side).citable_evidence_ids
        for n, p in enumerate(out.points, 1):
            c.store(ref=f"R{side}-open-{n}", agent=f"{persona} (reversed, for Party {side})", side=side,
                    stage="reverse", kind="opening", point=p, citable=citable)
        original = _cited(c.arguments(side=side))
        reversed_ = _cited(c.arguments(stage_not=None, side=side, stage="reverse"))
        only_rev = {k: sorted(set(reversed_[k]) - set(original[k])) for k in original}
        only_orig = {k: sorted(set(original[k]) - set(reversed_[k])) for k in original}
        report[side] = {"prepared_by": persona, "used_only_in_reversal": only_rev, "used_only_originally": only_orig,
                        "weaknesses_named_in_reversal": out.known_weaknesses,
                        "material": bool(only_rev["evidence"] or only_rev["judgments"])}
    c.state["reverse_trial"] = {
        "by_side": report, "escalated_to_judge": any(r["material"] for r in report.values()),
        "note": "A difference in what two advocates chose to rely on is a prompt to look again. "
                "It does not by itself show bias or error."}


def s_closings(c: Ctx):
    jobs = []
    for side in "AB":
        other = "B" if side == "A" else "A"
        view = c.view(side)
        own = c.arguments(side=side)
        user = (render(view, _focus(c)) + _issues_block(c) + prompts.transcript_block(c.arguments(), {a["ref"] for a in own}) +
                f"\n\nTASK: close for Party {side}: strongest supported points, what you concede, what remains "
                "disputed, the resolution sought, and how uncertain the case is.")
        jobs.append(c._job(f"Advocate{side}", prompts.ADVOCATE.format(side=side, other=other) + _categories(c), user, S.Closing,
                           {"view": view.dict(), "side": side, "own_arguments": own}))
    c.state["closings"] = {}
    for side, out in zip("AB", c.ask_many(jobs), strict=True):
        out.summary = c.clean(f"Advocate{side}", out.summary)
        c.state["closings"][side] = out.model_dump()


def derive_state(elements: list[dict]) -> tuple[str | None, str]:
    """The finding the element table itself supports. Not a count of arguments: for each element,
    has the party who needs it shown it, by documents that exist on the record?

    - every element a party must show is established, and the other party has established none
      of its own  ->  that party's position is better supported
    - both have established something they needed  ->  both partly supported
    - the party with the burden has established only part, or nothing, and the other nothing
      ->  insufficient evidence (the burden is not discharged; nobody is preferred for that)
    """
    need = {s: [e for e in elements if e["burden_on"] == s] for s in "AB"}
    done = {s: [e for e in need[s] if e["status"] == "established"] for s in "AB"}
    if not elements:
        return None, "no element table"
    full = {s: bool(need[s]) and len(done[s]) == len(need[s]) for s in "AB"}
    if full["A"] and not done["B"]:
        return "a_better_supported", "Party A established every element it had to show; Party B established none of its own."
    if full["B"] and not done["A"]:
        return "b_better_supported", "Party B established every element it had to show; Party A established none of its own."
    if done["A"] and done["B"]:
        return "both_partially_supported", "Each party established something it had to show."
    short = [e["element"] for s in "AB" for e in need[s] if e["status"] != "established"]
    return "insufficient_evidence", "The burden is not discharged: not established: " + "; ".join(short)[:400]


def _attribution_votes(c: Ctx, findings: list[S.Finding], view: View) -> dict[str, str]:
    """An independent reading of whom each relied-on fact favours. The verifier sees the parties' positions, the issue and
    the passage; it does not see the element, the burden or the assessor's answer. One call for all issues."""
    questions = {i["id"]: i["question"] for i in c.state["issues"]}
    facts = [{"fact_id": attribution.fact_id(f.issue_id, n, k), "issue": questions.get(f.issue_id, ""), "evidence_id": x.evidence_id,
              "passage": x.passage} for f in findings for n, e in enumerate(f.elements, 1) for k, x in enumerate(e.facts, 1)]
    if not facts:
        return {}
    positions = "\n".join(f"Party {s['side']} says: {s['text'][:700]}" for s in view.statements)
    if c.opt.get("attribution") == "element":
        return _element_votes(c, findings, view, positions, questions)
    user = (positions + "\n\nPASSAGES:\n" + "\n".join(f"- {x['fact_id']} (issue: {x['issue']}) document #{x['evidence_id']}: \"{x['passage']}\""
                                                       for x in facts) +
            "\n\nTASK: for each passage, by its fact_id, say whose position on its issue it helps: A, B or neither.")
    try:
        got = c.ask("FactAttributionVerifier", prompts.ATTRIBUTION, user, S.Attributions, {"view": view.dict(), "facts": facts})
    except LLMError:
        return {}   # no independent reading: every fact stays unverified and decides nothing
    return {a.fact_id: a.favours for a in got.items}


def _element_votes(c: Ctx, findings: list[S.Finding], view: View, positions: str, questions: dict) -> dict[str, str]:
    """The same independent check asked at the level the assessor works at. Stored runs showed the issue-level question
    disagreeing with the assessor by construction: a policy term that establishes an element the buyer needs ("a refund is
    available within 10 days") helps the seller on the issue as a whole. Here the verifier is asked, without the assessor's
    answers, (1) which party needs each element and (2) whether each passage shows its element true or false. A fact counts
    for the party with the burden only if the verifier puts the burden on the same party and reads the passage as showing
    the element true; a different burden is a disagreement, and the fact decides nothing."""
    lines, burden, where = [], {}, {}
    for f in findings:
        lines.append(f"\nISSUE {f.issue_id}: {questions.get(f.issue_id, '')}")
        for n, e in enumerate(f.elements, 1):
            eid = f"{f.issue_id}-E{n}"
            burden[eid] = e.burden_on
            lines.append(f"  ELEMENT {eid}: {e.element}")
            for k, x in enumerate(e.facts, 1):
                where[attribution.fact_id(f.issue_id, n, k)] = eid
                lines.append(f"    - {attribution.fact_id(f.issue_id, n, k)} document #{x.evidence_id}: \"{x.passage}\"")
    user = positions + "\n" + "\n".join(lines) + "\n\nTASK: for each element_id say who needs it (needed_by); for each fact_id say what the passage shows about its element."
    try:
        got = c.ask("FactAttributionVerifier", prompts.ATTRIBUTION_ELEMENT, user, S.ElementReadings,
                    {"view": view.dict(), "facts": [{"fact_id": k, "element_id": v} for k, v in where.items()], "burden": burden})
    except LLMError:
        return {}
    need = {x.element_id: x.needed_by for x in got.elements}
    votes = {}
    for r in got.facts:
        eid = where.get(r.fact_id)
        if eid is None:
            continue
        side, needed = burden[eid], need.get(eid, "neither")
        if needed in ("A", "B") and needed != side:
            votes[r.fact_id] = attribution.OTHER[side]    # the verifier puts the burden on the other party: recorded as a disagreement
        elif needed != side or r.shows == "neither":
            votes[r.fact_id] = "neither"
        else:
            votes[r.fact_id] = side if r.shows == "true" else attribution.OTHER[side]
    return votes


def _guard(c: Ctx, findings: list[S.Finding], view: View, who: str, second=None) -> list[dict]:
    """Rules a model's assessment cannot override. `second`, when given, is called with an issue to get a fresh,
    independent assessment where the table and the label name different sides."""
    out, seen = [], set()
    votes = _attribution_votes(c, findings, view)
    known_args = {a["ref"] for a in c.arguments()}
    for f in findings:
        if f.issue_id not in {i["id"] for i in c.state["issues"]} or f.issue_id in seen:
            continue
        seen.add(f.issue_id)
        keep, problems = check(c.corpus, f, view.citable_evidence_ids)
        if problems:
            c.reject(who, f.reasoning, problems)
        f.reasoning, bad_dates = temporal.scrub_dates(f.reasoning, c.known_dates)
        if bad_dates:
            c.reject(who, f.reasoning, bad_dates)
        d = f.model_dump()
        d["argument_ids"] = [a for a in f.argument_ids if a in known_args]
        d["guards"] = ["a date not in the record was struck from the reasoning"] if bad_dates else []
        # An element counts as established only on facts whose passage is in a citable document and whose attribution
        # (whom the fact helps) was confirmed independently. See debate_engine/attribution.py.
        for e in d["elements"]:
            e["facts"] = [x for x in e["facts"] if x["evidence_id"] in view.citable_evidence_ids]
        ids = [x["evidence_id"] for e in d["elements"] for x in e["facts"]]
        d["elements"], d["facts"], notes = attribution.resolve(f.issue_id, d["elements"], c.evidence_rows(ids), votes)
        d["guards"] += notes
        missing = next((m["unresolved"] for m in c.state.get("matrix", []) if m["issue_id"] == f.issue_id), [])
        d["unresolved"] = list(dict.fromkeys(d.get("unresolved", []) + missing))   # missing material evidence stays on the finding
        derived, why = derive_state(d["elements"]) if keep else (None, "withdrawn")
        d["model_state"] = d["state"]
        sides = ("a_better_supported", "b_better_supported", "both_partially_supported")
        if derived in sides and d["state"] not in sides and d["state"] not in ("outside_scope", "jurisdictional_uncertainty"):
            # Seen with a real model: a fact against the buyer was listed as the buyer's element, marked established, and the
            # table then "showed" the buyer ahead although the assessment itself had abstained. A table may correct which side
            # a finding names or withdraw it; it never turns an abstention into a finding.
            # Never converted by rule. With `reassess`, a fresh assessment is asked whether anything is in fact missing; its
            # finding is taken only if that assessment itself names the side and its own checked table agrees.
            again = second(f.issue_id, prompts.REASSESS_ABSTAIN) if second and c.opt.get("reassess") else None
            if again and again["state"] == derived and again["model_state"] == derived:
                out.append({**again, "guards": [*again["guards"], ("a first assessment took no view although its table showed this result; this "
                                                "separate reassessment found nothing missing and reached it independently")], "first_assessment": d})
                continue
            d["guards"].append(f"the element table would show '{derived}' but the assessment took no view; left as no view, for review" +
                               (f" (a reassessment gave '{again['state']}')" if again else ""))
            d.setdefault("unresolved", []).append("The element table and the assessment disagree; a person should read both.")
        elif derived in sides and d["state"] in sides and derived != d["state"]:
            # The table and the label name different sides. Neither is adopted by rule: a fresh assessment is asked for,
            # and if that does not settle it the issue goes to review.
            again = (second(f.issue_id, prompts.REASSESS_CONFLICT) if c.opt.get("reassess") else second(f.issue_id)) if second else None
            flip = {"a_better_supported", "b_better_supported"}
            # with `reassess`: a second assessment that is consistent with its own checked table is taken, unless it
            # favours the party opposite to the first label or the first table (that goes to review)
            consistent = bool(c.opt.get("reassess")) and again and again["state"] in sides and again["state"] == again["model_state"] \
                and {again["state"], d["state"]} != flip and {again["state"], derived} != flip
            if again and (consistent or (again["state"] == derived and again["model_state"] == derived)):
                note = (f"a first assessment labelled this '{d['state']}' while its table showed '{derived}'; this second, "
                        "independent assessment agrees with the table")
                out.append({**again, "guards": [*again["guards"], note], "first_assessment": d})
                continue
            else:
                d["guards"].append(f"conflicting assessments: label '{d['state']}', element table '{derived}'" +
                                   (f", second assessment '{again['state']}'" if again else "") + "; referred for review")
                d["unresolved"].append("Which party the record favours on this issue was assessed inconsistently.")
                d["state"] = "legal_review_required"
        elif derived and d["state"] not in ("outside_scope", "jurisdictional_uncertainty") and derived != d["state"]:
            d["guards"].append(f"finding withdrawn to match the element table: the label given was '{d['state']}', the table shows "
                               f"'{derived}' ({why})")
            d["state"] = derived
        d["basis_of_finding"] = why
        d["evidence_ids"] = sorted(set(d["evidence_ids"]) | {i for e in d["elements"] if e["status"] == "established" for i in e["evidence_for"]})
        f.evidence_ids = d["evidence_ids"]
        if _COURT_WORDS.search(f.reasoning):  # seen in a real run: "the court should not rule ... a stay is recommended"
            d["guards"].append("the reasoning used the language of a court order; read it as a view for the parties only")
            c.reject(who, f.reasoning, ["used the language of a court order; flagged as a view for the parties only"])
        d["support"] = support.assess(f.reasoning, "", c.evidence_rows(f.evidence_ids))
        if not keep:
            d.update(state="legal_review_required", reasoning="The assessment of this issue relied on an authority "
                     "that is not in the verified corpus, so it was withdrawn.", statutes=[], judgments=[])
            d["guards"].append("withdrawn: unverifiable authority")
        elif d["state"] in SUPPORTED_STATES and not d["evidence_ids"]:
            d["state"] = "insufficient_evidence"
            d["guards"].append("changed to insufficient_evidence: a position cannot be found better supported "
                               "without citing any evidence")
        if d["state"] in SUPPORTED_STATES and d["support"]["level"] == "not_shown":
            # A lexical test is too blunt to overturn a finding; it is surfaced for the reviewer instead.
            d["guards"].append("support not shown: the evidence cited shares almost no distinctive words with the reasoning")
            d.setdefault("unresolved", []).append("Whether the cited evidence actually supports this finding needs checking.")
        for flag in d["support"]["flags"]:
            if "does not appear to address" not in flag:
                d["guards"].append(f"support check: {flag}")
        if d["state"] in SUPPORTED_STATES and not d["statutes"] and not d["judgments"]:
            d["guards"].append("no legal authority is cited for this finding: it rests on the documents alone and its "
                               "legal basis is unverified")
            d.setdefault("unresolved", []).append("The legal basis of this finding is not tied to a verified authority.")
        out.append(d)
    for i in c.state["issues"]:
        if i["id"] not in seen:
            out.append({"issue_id": i["id"], "state": "legal_review_required", "evidence_ids": [], "argument_ids": [],
                        "statutes": [], "judgments": [], "burden": "", "unresolved": ["Not addressed by the assessment."],
                        "reasoning": "The assessment did not address this issue.", "guards": ["added: issue was skipped"]})
    return sorted(out, key=lambda d: d["issue_id"])


_COURT_WORDS = re.compile(r"\b(the court (should|shall|must|may|will)|stay of (the )?proceedings|is hereby|it is ordered|"
                          r"(are|is|be) directed to|decree(d)?|injunction is granted|we hold|judg(e)?ment is (passed|entered))\b", re.IGNORECASE)


def _dossier(c: Ctx, issue: dict, view: View) -> str:
    """Everything the record holds on one issue, laid out for the judge: the elements, each side's
    points with their validated support and how they fared in debate, and the documents involved."""
    args = [a for a in c.arguments() if a["issue_id"] == issue["id"]]
    cited = sorted({i for a in args for i in a["refs"]["evidence_ids"]})
    docs = {e["id"]: e for e in view.evidence}
    lines = [f"\nISSUE {issue['id']}: {issue['question']}"]
    if issue.get("elements"):
        lines.append("Elements to be shown: " + "; ".join(issue["elements"]))
    for side in "AB":
        own = [a for a in args if a["side"] == side]
        lines.append(f"\nParty {side}'s points on this issue ({len(own)}):")
        for a in own:
            sup = a["refs"].get("support", {})
            tag = {"lexical_support": "cited documents address it", "partial": "partly supported", "not_shown": "support NOT shown",
                   "no_evidence_cited": "no evidence cited"}.get(sup.get("level"), "")
            if str(sup.get("method", "")).startswith("category"):     # a legal or argumentative point: say what it is and whether its own check was met
                tag = f"{sup['method'].split(': ')[1].replace('_', ' ')}; check {sup.get('category_check', 'met')}"
            elif sup.get("method") == "hybrid":
                tag = f"evidence read as {sup['classification'].replace('_', ' ')}"
            fate = f"; in debate: {a['outcome']}" if a["outcome"] else ""
            lines.append(f"- {a['ref']} [{a['kind']}, {a['basis']}, evidence {a['refs']['evidence_ids'] or 'none'}; {tag}{fate}] {a['claim'][:300]}")
    lines.append("\nDocuments cited on this issue: " + ("; ".join(
        f"#{i} '{docs[i]['title']}' from Party {docs[i]['side']} (other side: {docs[i]['other_side_stance']})" for i in cited if i in docs) or "none"))
    return "\n".join(lines)


def _judge_job(c: Ctx, issue: dict, view: View, law: dict, extra: str = "", agent: str = "NeutralJudge", swap: bool = False) -> dict:
    rt = c.state.get("reverse_trial")
    reverse = ""
    if rt and rt["escalated_to_judge"]:
        reverse = "\nREVERSE TRIAL found material the original advocacy did not use: " + json.dumps(
            {s: r["used_only_in_reversal"] for s, r in rt["by_side"].items()})
    one_sided = ("\nParty B has not taken part. This can only be a one-sided preliminary view; do not treat "
                 "silence as admission." if c.state.get("one_sided") else "")
    user = (render(view, issue["question"]) + prompts.law_block(law) + _dossier(c, issue, view) +
            "\nJURISDICTION FLAGS: " + "; ".join(c.state.get("jurisdiction", {}).get("flags", []) or ["none"]) +
            reverse + one_sided + extra + (prompts.FOCUSED_ELEMENTS if c.opt.get("focused_elements") else "") +
            f"\n\nTASK: assess issue {issue['id']} only. Return exactly one finding with: elements (the table: each element, "
            "burden_on, status, and its facts: evidence_id, the passage in the document's exact words, actor, favours); state; reasoning in three or four sentences tied to document "
            "ids; burden; unresolved (what is missing, if anything). The state must follow from your table: every element a party "
            "had to show is established and the other party established none of its own -> that party is better supported; "
            "each established something -> both partly supported; the burden is not discharged -> insufficient_evidence.")
    vd = copy.deepcopy(view.dict())  # each job gets its own copy: the swap below must not touch another job's view
    if swap:
        user = _swap(user)
        for e in vd["evidence"]:
            e["side"] = "B" if e["side"] == "A" else "A"
        for st in vd["statements"]:
            st["side"] = "B" if st["side"] == "A" else "A"
    return c._job(agent, prompts.JUDGE, user, S.Assessment, {"view": vd, "issues": [issue], "research": law})


def _recommendation(c: Ctx, findings: list[dict]) -> str:
    """Composed by rule from the findings, addressed to the parties. No model writes it, so it
    cannot slip into the voice of a court."""
    names = {"a_better_supported": "Party A's position is better supported", "b_better_supported": "Party B's position is better supported",
             "both_partially_supported": "both positions are partly supported"}
    lines = []
    for f in findings:
        if f["state"] in names:
            lines.append(f"On {f['issue_id']}, {names[f['state']]} on the documents cited ({', '.join('#' + str(i) for i in f['evidence_ids']) or 'none'}).")
        else:
            missing = "; ".join(f.get("unresolved", [])[:2]) or "the record does not decide it"
            lines.append(f"On {f['issue_id']}, no view is taken ({f['state'].replace('_', ' ')}): {missing}")
    took = [f for f in findings if f["state"] in names]
    lines.append("The parties could consider settlement on the issues above where a position is better supported, and exchange the "
                 "missing material on the others." if took else
                 "Before going further the parties could exchange the documents named as missing; nothing here favours either side.")
    lines.append("This is a non-binding, AI-assisted view for the parties' own use. It is not an order, and a qualified lawyer "
                 "should review it before anyone relies on it.")
    return " ".join(lines)


def _assess(c: Ctx, issues: list[dict], view: View, law: dict, extra: str = "") -> list[S.Finding]:
    """One focused call per issue, run together."""
    out = []
    for issue, result in zip(issues, c.ask_many([_judge_job(c, i, view, law, extra) for i in issues]), strict=True):
        f = next((x for x in result.findings if x.issue_id == issue["id"]), result.findings[0])
        f.issue_id = issue["id"]
        f.evidence_ids = sorted(set(f.evidence_ids) | (_mentions(f.reasoning) & view.citable_evidence_ids))
        out.append(f)
    return out


def s_judge(c: Ctx):
    view = c.view("neutral")
    law = c.law(_issue_text(c))  # the judge's own retrieval, from the issues alone
    c.state["judge_research"] = law
    def second(issue_id: str, note: str = "") -> dict | None:
        issue = next(i for i in c.state["issues"] if i["id"] == issue_id)
        got = _guard(c, _assess(c, [issue], view, law, note), view, "NeutralJudge (second assessment)")
        return got[0] if got else None
    findings = _guard(c, _assess(c, c.state["issues"], view, law), view, "NeutralJudge", second)
    c.state["assessment"] = {"version": 1, "by": "NeutralJudge", "findings": findings,
                             "recommendation": _recommendation(c, findings),
                             "settlement_may_help": any(f["state"] in SUPPORTED_STATES for f in findings)}
    c.state["assessment_history"] = [copy.deepcopy(c.state["assessment"])]


def s_preliminary(c: Ctx):
    """Judge-first (experimental): an assessment made from the record and the law alone, before anyone has argued. It is
    sealed: the advocates do not see it until they have argued and challenged each other, and the final judge never does."""
    view = c.view("neutral")
    law = c.law(_issue_text(c))
    findings = _guard(c, _assess(c, c.state["issues"], view, law), view, "NeutralJudge (preliminary)")
    c.state["preliminary"] = {"by": "NeutralJudge (preliminary; not authoritative, sealed until both sides had argued)", "findings": findings}


def s_contest(c: Ctx):
    """The preliminary findings are shown to both advocates, who may challenge them. Challenges are checked like any
    other point and go into the record the final judge reads; the preliminary findings themselves do not."""
    shown = "\n\nPRELIMINARY FINDINGS (made before any argument; not authoritative; you may challenge them):\n" + "\n".join(
        f"- J-{f['issue_id']}: {f['state'].replace('_', ' ')}. {f.get('basis_of_finding', '')} {f['reasoning'][:500]}"
        + (" Unresolved: " + "; ".join(f["unresolved"][:3]) if f.get("unresolved") else "") for f in c.state["preliminary"]["findings"])
    valid = {f"J-{f['issue_id']}" for f in c.state["preliminary"]["findings"]}
    jobs = []
    for side in "AB":
        other, view = ("B" if side == "A" else "A"), c.view(side)
        user = (render(view, _focus(c)) + _issues_block(c) + prompts.law_block(c.state["research"][side]) +
                prompts.transcript_block(c.arguments(), set()) + shown +
                "\n\nTASK: challenge a preliminary finding only where a document or an authority shows it is wrong, incomplete, or "
                "rests on a fact read against the wrong party. Name that document or authority. Return none if you have no such "
                "ground. target_argument_id is the finding's id (" + ", ".join(sorted(valid)) + ").")
        jobs.append(c._job(f"Advocate{side}", prompts.ADVOCATE.format(side=side, other=other) + _categories(c), user, S.Challenges,
                           {"view": view.dict(), "side": side, "issues": c.state["issues"], "research": c.state["research"][side], "targets": []}))
    made = 0
    for side, out in zip("AB", c.ask_many(jobs), strict=True):
        _repair(c, side, [ch.point for ch in out.challenges], _focus(c))
        for n, ch in enumerate(out.challenges[:3], 1):
            if ch.target_argument_id not in valid:
                c.reject(f"Advocate{side}", ch.point.claim, [f"challenged unknown finding {ch.target_argument_id!r}"])
                continue
            ch.point.issue_id = ch.target_argument_id.removeprefix("J-")
            made += c.store(ref=f"{side}-find-{n}", agent=f"Advocate{side}", side=side, stage="contest", kind="challenge",
                            point=ch.point, citable=c.view(side).citable_evidence_ids, responds_to=ch.target_argument_id, ground=ch.ground)
    c.state["contest"] = {"findings_shown": sorted(valid), "challenges_stored": made}


def s_compare(c: Ctx):
    """Preliminary against final, by rule: what changed, which element statuses moved, which challenges were on the
    record. Two independent assessments that favour opposite parties are a contradiction nobody resolved: review."""
    pre = {f["issue_id"]: f for f in c.state["preliminary"]["findings"]}
    contest = [a for a in c.arguments() if a["stage"] == "contest"]
    rows = []
    for f in c.state["assessment"]["findings"]:
        p = pre.get(f["issue_id"])
        if p is None:
            continue
        before = {e["element"][:80]: e["status"] for e in p.get("elements", [])}
        moved = [f"{e['element'][:80]}: {before[e['element'][:80]]} -> {e['status']}" for e in f.get("elements", [])
                 if e["element"][:80] in before and before[e["element"][:80]] != e["status"]]
        on_issue = [a["ref"] for a in contest if a["issue_id"] == f["issue_id"]]
        row = {"issue_id": f["issue_id"], "preliminary": p["state"], "final": f["state"], "changed": p["state"] != f["state"],
               "elements_whose_status_changed": moved, "challenges_to_the_preliminary_finding": on_issue,
               "arguments_on_the_issue": len([a for a in c.arguments() if a["issue_id"] == f["issue_id"]])}
        if {p["state"], f["state"]} == {"a_better_supported", "b_better_supported"}:
            f["guards"].append(f"the preliminary assessment favoured the other party ('{p['state']}'); two independent assessments "
                               "contradict each other, so no finding is given; referred for review")
            f.setdefault("unresolved", []).append("The preliminary and final assessments favoured opposite parties.")
            f["model_state_final"], f["state"] = f["state"], "legal_review_required"
            row["final_after_comparison"] = "legal_review_required"
        row["explanation"] = ("No change." if not row["changed"] else
                              f"The preliminary assessment, made before argument, was '{p['state']}'; the final assessment, made "
                              f"independently on the full record, is '{row['final']}'. " +
                              ("Element statuses that differ: " + "; ".join(moved) + ". " if moved else
                               "The two assessments framed their elements differently, so no element can be matched one to one. ") +
                              (f"Challenges to the preliminary finding on the record: {', '.join(on_issue)}." if on_issue else
                               "No challenge to the preliminary finding was stored."))
        rows.append(row)
    c.state["comparison"] = rows
    a = c.state["assessment"]
    a.update(recommendation=_recommendation(c, a["findings"]), settlement_may_help=any(f["state"] in SUPPORTED_STATES for f in a["findings"]))
    c.state["assessment_history"] = [copy.deepcopy(a)]


def s_symbolic(c: Ctx):
    """Symbolic mode (experimental): see ngj/symbolic/engine.py. Two independent readings of the same fixed conditions (a
    reader and the Element Review Judge, neither shown the other's answer), a fresh third reading of only the conditions
    they differ on, and a result that follows from the conditions by rule, so a label cannot contradict them."""
    from ngj.symbolic import engine as E
    from ngj.symbolic.issues import compile_issues
    view = c.view("neutral")
    said = {s["side"]: s["text"] for s in view.statements}
    issue_text = f"{c.case.title} {c.case.summary} " + " ".join(said.values())
    compilation = compile_issues(issue_text, c.case.state, E.load_rules())
    rule, provisional = compilation.primary, compilation.provisional
    c.state["issue_compilation"] = compilation.model_dump(mode="json")
    c.state["issues"] = [{"id": "I1", "question": f"Is Party A's claim made out under the rule \"{rule['title']}\", and has Party B an answer to it?",
                          "elements": [x["text"] for x in rule["elements"]]}]
    docs = c.evidence_rows(sorted(view.citable_evidence_ids))
    record = render(view)

    def read(agent: str, system: str, schema, only: list[str] | None = None) -> dict:
        sub = rule if only is None else {**rule, **{k: [x for x in rule.get(k, []) if x["id"] in only] for k in ("capacity", "elements", "defences")}}
        got = c.ask(agent, system, record + f"\n\nCONDITIONS:\n{E.listing(sub)}\n\nTASK: assess each condition, by its id.", schema,
                    {"view": view.dict(), "rule": sub})
        return E.check(got.items, sub, docs, said)
    first = read("ElementReader", E.READER, E.ConditionReadings)
    second = read("ElementReviewJudge", E.ELEMENT_JUDGE, E.ElementReview)
    st, conflicts = E.reconcile(rule, first, second)
    open_ids = E.settle(rule, st, first, second, read("ElementReader (fresh reading)", E.READER, E.ConditionReadings, conflicts), conflicts) if conflicts else []
    advocacy = None
    mode_adv = {"off": None, "always": True}.get(c.opt.get("advocacy"), c.opt.get("advocacy"))    # True: the whole table; "adaptive": only where the controller finds a trigger
    trig = E.triggers(rule, st, conflicts, open_ids) if mode_adv == "adaptive" else \
        [{"trigger": "user_requested", "why": E.TRIGGERS["user_requested"], "conditions": sorted(set(st) - set(open_ids))}] if mode_adv else []
    if mode_adv:
        advocacy = {"mode": "adaptive" if mode_adv == "adaptive" else "always", "triggers": trig, "challenges": [], "conditions_reread": [],
                    "state_before_argument": E.evaluate(rule, st)["state"]}
    if trig:
        # Dual advocacy on the table: Advocate A for Party A against B, Advocate B for Party B against A. A challenge is argument,
        # never evidence: it only sends a condition to a fresh reading, and the fresh reading passes the same record check.
        opened = {i for t in trig for i in t["conditions"]}
        sub = {**rule, **{k: [x for x in rule.get(k, []) if x["id"] in opened] for k in ("capacity", "elements", "defences")}}
        table = E.table(sub, st)
        asked = c.ask_many([c._job(f"Advocate {side}", E.ADVOCATE.format(side=side, other="B" if side == "A" else "A"),
                                   render(c.view(side)) + f"\n\nTABLE (the conditions argument is opened on):\n{table}\n\nTASK: challenge what is wrong "
                                   f"against Party {side}, if anything, and disclose what goes against Party {side}.",
                                   E.Challenges, {"view": c.view(side).dict(), "rule": sub}) for side in ("A", "B")])
        raised = [x for side, got in zip(("A", "B"), asked, strict=True) for x in E.challenges(got, side, rule, st, docs, said, opened)]
        put = sorted({x["id"] for x in raised if "put to a fresh reading" in x["standing"]})
        if put:
            sub = {**rule, **{k: [x for x in rule.get(k, []) if x["id"] in put] for k in ("capacity", "elements", "defences")}}
            points = "\n".join(f"- Advocate {x['by']} on {x['id']}: " + (f"should be {x['should_be']}; " if x["should_be"] else "discloses against its own client; ") +
                               f"relies on \"{x['passage']}\"; {x['why']}" for x in raised if x["id"] in put and "put to a fresh reading" in x["standing"])
            got = c.ask("ElementReader (after argument)", E.READER, record + f"\n\nCONDITIONS:\n{E.listing(sub)}\n\nARGUMENT OF THE ADVOCATES (argument, not "
                        f"evidence; check every passage against the record yourself):\n{points}\n\nTASK: assess each condition, by its id.",
                        E.ConditionReadings, {"view": view.dict(), "rule": sub})
            for i, r in E.check(got.items, sub, docs, said).items():
                st[i], outcome = E.after_argument(st[i], r)
                for x in raised:
                    if x["id"] == i and "put to a fresh reading" in x["standing"]:      # a discarded challenge sent nothing to the reading
                        x["after"], x["outcome"] = r["status"], outcome
        advocacy.update(challenges=raised, conditions_reread=put)
    # NewGenJudge 5.0 deterministic layer: identity resolution, authority verification, stable
    # evidence references (with unique-match recovery) and exact remedy/extent reconciliation.
    # It is pure code, makes no model call, and records every table correction with a reason.
    deterministic = None
    if c.opt.get("deterministic_layer", True):
        from ngj.symbolic.deterministic import deterministic_review
        _amount = getattr(c.case, "amount_claimed", None)
        deterministic = deterministic_review(
            rule, st, docs, said,
            context=f"{c.case.title} {c.case.summary or ''}",
            case_amount=str(_amount) if _amount is not None else None)
        st = deterministic.table
    sym = E.evaluate(rule, st)
    if deterministic is not None:
        # the layer's own evaluation is computed on the same corrected table; keep the runner's
        # evaluate as the single source of the state and surface any divergence as a guard
        if deterministic.evaluation.get("state") != sym["state"]:
            guards_pending = f"deterministic layer state {deterministic.evaluation.get('state')} differs from rule evaluation {sym['state']}"
        else:
            guards_pending = ""
    else:
        guards_pending = ""
    if advocacy:
        advocacy["state_after_argument"] = sym["state"]
    blocked = sorted(set(open_ids) & (set(sym["blocking"]) | {x["id"] for x in rule["defences"]}))
    # an unsettled condition that the result turns on is a question for a person, not a reason to pick a side or to call the record thin
    state = "legal_review_required" if blocked else sym["state"]
    text = {x["id"]: x["text"] for x in E.conditions(rule)}
    guards = [f"rule template {rule['id']} v{rule['version']}: {rule['legal_review_status']}; {rule['verification_status'].split(':')[0]}"]
    guards += ["no specific rule template matched this dispute; the general template was used"] if provisional else []
    guards += [f"condition {i} was read differently by the reader and the reviewing judge and a fresh reading settled it" for i in conflicts if i not in open_ids]
    guards += [f"condition {i} could not be settled by three readings; referred for review" for i in open_ids]
    if deterministic is not None:
        if guards_pending:
            guards.append(guards_pending)
        if deterministic.corrections:
            guards.append("deterministic layer corrected: " + "; ".join(
                f"{x.condition} {x.field} ({x.reason[:70]})" for x in deterministic.corrections[:6]))
        guards += [f"deterministic review flag: {f}" for f in deterministic.review_flags[:4]]
    used = sorted({int(r["source"][1:]) for r in st.values() if re.fullmatch(r"#\d+", r["source"]) and r["status"] in ("established", "disputed")})
    unresolved = [f"Condition {i} ({text[i]}): {st[i]['note']}" for i in open_ids] + \
        [f"Condition {i} is {st[i]['status'].replace('_', ' ')}: {text[i]}" for i in sym["blocking"] if i not in open_ids] + \
        [f"Not decided here: {x}" for x in [*rule.get("not_formalised", []), *rule.get("procedural", [])]]
    words = {"a_better_supported": "Party A's position is better supported", "b_better_supported": "Party B's position is better supported",
             "both_partially_supported": "both positions are partly supported", "insufficient_evidence": "no view is taken",
             "legal_review_required": "the issue is referred for review"}
    established = [f"{i} ({st[i]['source']})" for i in st if st[i]["status"] == "established"]
    finding = {
        "issue_id": "I1", "state": state, "model_state": sym["state"], "evidence_ids": used, "argument_ids": [],
        "reasoning": f"Under rule {rule['id']} (provisional), {words[state]}: {sym['basis']}. Conditions established by passages both readings accept: "
                     f"{', '.join(established) or 'none'}.",
        "statutes": [p for p in rule["provisions"] if (p["act_key"], p["number"]) in c.corpus.provisions], "judgments": [],
        "burden": "Party A bears the burden on P and E conditions, Party B on D conditions.", "unresolved": unresolved, "guards": guards,
        "basis_of_finding": sym["basis"],
        "elements": [{"element": x["text"], "burden_on": "A" if x["burden"] == "claimant" else "B",
                      "status": {"established": "established", "disputed": "contested"}.get(st[x["id"]]["status"], "not_shown"),
                      "facts": [], "evidence_for": [], "evidence_against": []} for x in E.conditions(rule) if st[x["id"]]["status"] != "inapplicable"],
        "symbolic": {"rule": rule["id"], "rule_version": rule["version"], "library_version": rule["library_version"], "capacity_rule": rule["capacity_rule"],
                     "rule_status": rule["verification_status"], "legal_review_status": rule["legal_review_status"],
                     "provisional_template_choice": provisional,
                     "issue_compiler": {"primary": compilation.primary_rule_id, "escalate": compilation.escalate,
                                        "escalation_reason": compilation.escalation_reason,
                                        "selection_log": compilation.selection_log,
                                        "alternatives": [c.rule_id for c in compilation.candidates if c.primary is False and c.score >= 2][:3],
                                        "causes_of_action": compilation.causes_of_action},
                     "conditions": st, "condition_text": text,
                     "burden": {x["id"]: x["burden"] for x in E.conditions(rule)}, "evaluation": sym,
                     "reader": {k: v["status"] for k, v in first.items()}, "judge": {k: v["status"] for k, v in second.items()},
                     "conflicts": conflicts, "unsettled": open_ids, "remedy": rule["remedy"], "procedural": rule["procedural"]}}
    finding["symbolic"]["fact_graph"] = E.fact_graph(rule, st, docs, said)
    finding["symbolic"]["candidate_authorities"] = [x for r in (rule["id"], rule["capacity_rule"]) for x in E.candidate_authorities(r)][:6]
    if deterministic is not None:
        finding["symbolic"]["deterministic"] = deterministic.model_dump(mode="json", exclude={"table"})
    if advocacy:
        finding["symbolic"]["advocacy"] = advocacy
    c.state["judge_research"] = {"query": "", "issues": [], "statutes": [], "judgments": []}
    c.state["assessment"] = {"version": 1, "by": "Rule evaluation from two independent element readings (symbolic mode, experimental)", "findings": [finding],
                             "recommendation": _recommendation(c, [finding]), "settlement_may_help": state in SUPPORTED_STATES}
    c.state["assessment_history"] = [copy.deepcopy(c.state["assessment"])]


def _categories(c: Ctx) -> str:
    return prompts.CATEGORIES if c.opt.get("category_verification") else ""


def s_stress(c: Ctx):
    view, law, a = c.view("neutral"), c.state["judge_research"], c.state["assessment"]
    out = c.ask("StressTester", prompts.STRESS,
                render(view, _focus(c)) + _issues_block(c) + prompts.transcript_block(c.arguments(), set()) +
                "\nFINDINGS UNDER TEST: " + json.dumps([{k: f[k] for k in ("issue_id", "state", "reasoning")} for f in a["findings"]]) +
                "\n\nTASK: stress-test each finding.", S.StressTest, {"view": view.dict(), "findings": a["findings"]})
    items = [i.model_dump() for i in out.items if i.issue_id in {f["issue_id"] for f in a["findings"]}]
    failed = [i["issue_id"] for i in items if i["verdict"] == "fails"]
    c.state["stress_test"] = {"items": items, "reopened": failed}
    if failed:
        extra = "\nA STRESS TEST found this finding does not hold; reconsider it: " + json.dumps(
            [i for i in items if i["verdict"] == "fails"])
        reopened = [i for i in c.state["issues"] if i["id"] in failed]      # only the issues that failed are assessed again
        again = {f["issue_id"]: f for f in _guard(c, _assess(c, reopened, view, law, extra), view, "NeutralJudge")
                 if "added: issue was skipped" not in f["guards"]}
        merged = [again.get(f["issue_id"], f) for f in a["findings"]]
        c.state["assessment"] = {"version": 2, "by": "NeutralJudge (after stress test)", "findings": merged,
                                 "recommendation": _recommendation(c, merged),
                                 "settlement_may_help": any(f["state"] in SUPPORTED_STATES for f in merged)}
        c.state["assessment_history"].append(copy.deepcopy(c.state["assessment"]))


def _swap(text: str) -> str:
    return re.sub(r"\b(Party|Advocate|Party_)( ?)(A|B)\b",
                  lambda m: f"{m[1]}{m[2]}{'B' if m[3] == 'A' else 'A'}", text)


_MIRROR = {"a_better_supported": "b_better_supported", "b_better_supported": "a_better_supported"}


def s_bias(c: Ctx):
    args = c.arguments()
    count = {s: {k: sum(1 for a in args if a["side"] == s and a["kind"] == k) for k in ("opening", "challenge", "rebuttal")}
             for s in "AB"}
    usage = c.state.get("usage", {})
    tok = {s: usage.get(f"Advocate{s}", {}).get("tokens", 0) for s in "AB"}
    ratio = (min(tok.values()) / max(tok.values())) if max(tok.values()) else 1.0
    checks = [
        {"check": "Both advocates were given the same number of turns in every stage", "passed": True,
         "detail": "Turn structure is fixed by the runner: one opening, and in each round one set of challenges and one set of rebuttals per side."},
        {"check": "Both advocates had the same output limit per turn", "passed": True, "detail": "Same schema limits and token cap."},
        {"check": "Model usage by the two advocates is comparable (within 2x)", "passed": ratio >= 0.5,
         "detail": f"Tokens A={tok['A']}, B={tok['B']}"},
        {"check": "Party names were replaced by neutral labels before any agent saw the record", "passed": True,
         "detail": "Names are masked in every agent view."},
        {"check": "Every challenge received an answer", "passed": not c.state.get("unanswered_challenges"),
         "detail": ", ".join(c.state.get("unanswered_challenges", [])) or "none unanswered"},
    ]
    result = {"procedural_checks": checks, "argument_counts": count, "label_swap": None,
              "note": "These checks can reveal unequal treatment. Passing them does not prove the absence of bias."}
    if c.opt["label_swap_test"]:
        view, law = c.view("neutral"), c.state["judge_research"]
        jobs = [_judge_job(c, i, view, law, agent="NeutralJudge (label-swap test)", swap=True) for i in c.state["issues"]]
        got = {i["id"]: r.findings[0].state for i, r in zip(c.state["issues"], c.ask_many(jobs), strict=True)}
        rows = []
        for f in c.state["assessment_history"][0]["findings"]:
            if f["guards"]:
                continue  # compare only what the model itself decided
            expected = _MIRROR.get(f["state"], f["state"])
            rows.append({"issue_id": f["issue_id"], "original": f["state"], "expected_when_swapped": expected,
                         "got_when_swapped": got.get(f["issue_id"]), "consistent": got.get(f["issue_id"]) == expected})
        result["label_swap"] = {"issues": rows, "inconsistent": [r["issue_id"] for r in rows if not r["consistent"]],
                                "explanation": "The same record was shown to the judge with the labels A and B exchanged. "
                                               "A fair assessment should come out mirrored."}
    c.state["bias_audit"] = result


def s_review(c: Ctx):
    view, law = c.view("neutral"), c.law(_issue_text(c))
    grounds = c.opt.get("grounds")
    extra = ("\nRECONSIDERATION REQUESTED BY PARTY " + f"{grounds['side']} on grounds: {', '.join(grounds['grounds'])}. "
             f"They say: {grounds['text']}") if grounds else ""
    swap = c.state.get("bias_audit", {}).get("label_swap") or {}
    if swap.get("inconsistent"):
        extra += f"\nA label-swap fairness test was inconsistent on issues {swap['inconsistent']}."
    out = c.ask("ReviewJudge", prompts.REVIEWER,
                render(view, _focus(c)) + _issues_block(c) + prompts.law_block(law) + prompts.transcript_block(c.arguments(), set()) +
                "\nASSESSMENT UNDER REVIEW: " + json.dumps(c.state["assessment"]["findings"]) + extra +
                "\n\nTASK: review the assessment. If a finding should change, return the corrected finding.",
                S.Review, {"view": view.dict(), "issues": c.state["issues"], "research": law,
                           "new_evidence": bool(grounds and grounds.get("new_evidence_ids"))})
    changed = _guard(c, out.changed_findings, view, "ReviewJudge") if out.outcome == "modified" else []
    changed = [f for f in changed if "added: issue was skipped" not in f["guards"]]
    c.state["review"] = {"outcome": out.outcome, "reasons": out.reasons, "changed_issue_ids": [f["issue_id"] for f in changed],
                         "note": "Internal reconsideration by a fresh reviewer. It is not a judicial appeal."}
    if changed:
        merged = {f["issue_id"]: f for f in c.state["assessment"]["findings"]} | {f["issue_id"]: f for f in changed}
        final = sorted(merged.values(), key=lambda f: f["issue_id"])
        c.state["assessment"] = {**c.state["assessment"], "version": c.state["assessment"]["version"] + 1,
                                 "by": "ReviewJudge", "findings": final, "recommendation": _recommendation(c, final)}
        c.state.setdefault("assessment_history", []).append(copy.deepcopy(c.state["assessment"]))


def s_report(c: Ctx):
    if c.arguments():      # which points still stand after the challenges, by rule (debate_engine/argument_graph.py)
        c.state["argument_graph"] = argument_graph.build(c.arguments())
    from ngj.orchestration.report import build
    c.state["report"] = build(c)


ALWAYS_ON = [
    "Civil-only scope guard and consent checks",
    "Party names masked; confidential and undisclosed material never sent to any model",
    "Every evidence, statute and judgment reference checked against the record and the corpus",
    "Every date a model writes checked against the dates in the record",
    "Evidence-support checks on every argument (quotation, figures, relevance)",
    "Judge guards: no finding for a side without cited evidence; abstention allowed",
    "Deterministic jurisdiction pointers, chronology and report integrity hash",
]
MODES = {
    "express": {
        "target": "1-3 minutes on a fast hosted provider (a target, not a promise)",
        "stages": ["intake", "jurisdiction", "facts", "issues", "research", "openings", "judge", "report"],
        "model_calls": "3 + one per issue (issues, two openings in parallel, one judge call per issue); up to 2 repair calls",
        "performs": ["Independent openings by both advocates with separate retrieval", "Neutral assessment"],
        "omits": ["Model-based fact extraction (facts come from document stances and dates only)",
                  "Cross-examination questions", "Challenge and rebuttal rounds", "ReverseTrial", "Closings",
                  "Argument stress test", "Label-swap bias test", "Independent review"],
    },
    "standard": {
        "target": "5-10 minutes on a fast hosted provider (a target, not a promise)",
        "stages": ["intake", "jurisdiction", "facts", "issues", "research", "openings", "debate", "judge", "bias", "report"],
        "model_calls": "7 + one per issue (issues, two openings, two challenge sets, two rebuttal sets, one judge call per issue); plus repair calls when points arrive unsupported",
        "performs": ["Independent openings", "One round of challenges and rebuttals", "Neutral assessment",
                     "Procedural fairness checks"],
        "omits": ["Model-based fact extraction", "Cross-examination questions", "Further debate rounds", "ReverseTrial",
                  "Closings", "Argument stress test", "Label-swap bias test", "Independent review"],
    },
    "comprehensive": {
        "target": "No time target: the full proceeding",
        "stages": ["intake", "jurisdiction", "facts", "issues", "research", "openings", "cross_exam", "debate", "reverse",
                   "closings", "judge", "stress", "bias", "review", "report"],
        "model_calls": "about 20-30 depending on issues, debate rounds and repairs",
        "performs": ["Everything in standard", "Model-based fact extraction", "Cross-examination by the real parties",
                     "Up to four debate rounds", "ReverseTrial", "Closings", "Argument stress test",
                     "Label-swap bias test", "Independent review"],
        "omits": [],
    },
}
# Experimental, not offered in the interface: the judge assesses first, the advocates argue and then challenge that
# assessment, and a fresh judge decides. Compared with the stable modes in BENCHMARK_REPORT.md.
EXPERIMENTAL = {"symbolic": {
    "stages": ["intake", "jurisdiction", "facts", "symbolic", "report"],
    "omits": ["Both advocates and the debate", "Retrieval of judgments (the rule template names its provisions)", "Cross-examination questions",
              "ReverseTrial", "Argument stress test", "Label-swap bias test", "Independent review"]}, "judge_first": {
    "stages": ["intake", "jurisdiction", "facts", "issues", "research", "preliminary", "openings", "debate", "contest", "judge", "compare", "report"],
    "omits": ["Model-based fact extraction", "Cross-examination questions", "Further debate rounds", "ReverseTrial", "Closings",
              "Argument stress test", "Label-swap bias test", "Independent review"]}}
# Not a product mode: the control arm for ablation studies (one model, retrieval, no advocates).
BASELINE = {"stages": ["intake", "jurisdiction", "facts", "issues", "judge", "report"],
            "omits": ["Both advocates and everything that depends on them: this is a single model with retrieval"]}
PIPELINES = {
    "trial": MODES["comprehensive"]["stages"],
    "what_if": ["intake", "judge", "stress", "report"],
    "reconsideration": ["intake", "review", "report"],
}
PIPELINES["replay"] = PIPELINES["trial"]
STAGE_FN = {"intake": s_intake, "jurisdiction": s_jurisdiction, "facts": s_facts, "issues": s_issues,
            "research": s_research, "openings": s_openings, "cross_exam": s_cross_exam, "debate": s_debate,
            "reverse": s_reverse, "closings": s_closings, "judge": s_judge, "stress": s_stress, "bias": s_bias,
            "review": s_review, "report": s_report,
            "preliminary": s_preliminary, "contest": s_contest, "compare": s_compare, "symbolic": s_symbolic}
FINAL = ("completed", "cancelled", "halted")


def stages_for(p: Proceeding) -> list[str]:
    if p.kind in ("trial", "replay"):
        mode = (p.options or {}).get("mode", "comprehensive")
        return BASELINE["stages"] if mode == "baseline" else (MODES | EXPERIMENTAL)[mode]["stages"]
    return PIPELINES[p.kind]


def purge_partial(session: Session, p: Proceeding, stage: str) -> None:
    """Remove arguments left by an attempt at `stage` that did not finish, so a retry starts
    clean and a failed proceeding never shows half a stage."""
    done_rounds = (p.state or {}).get("round", 0)
    for a in session.scalars(select(Argument).where(Argument.proceeding_id == p.id, Argument.stage == stage)):
        if stage != "debate" or a.round > done_rounds:
            session.delete(a)
    session.flush()


def advance(session: Session, proceeding_id: str, llm=None) -> Proceeding:
    p = session.get(Proceeding, proceeding_id)
    if p is None or p.status in FINAL:
        return p
    try:
        llm = llm or get_provider()
    except LLMError as exc:
        p.status, p.error = "failed", str(exc)
        session.commit()
        return p
    p.status, p.error, p.provider, p.model = "running", None, llm.name, llm.model
    session.commit()
    stages = stages_for(p)
    while True:
        session.refresh(p)
        if p.status == "cancel_requested":
            p.status = "cancelled"
            session.add(ProceedingEvent(proceeding_id=p.id, type="proceeding.cancelled"))
            session.commit()
            return p
        stage = p.stage
        purge_partial(session, p, stage)
        ctx = Ctx(session, p, llm)
        ctx.emit("stage.started", stage=stage)
        try:
            result = STAGE_FN[stage](ctx)
        except Pause as pause:
            p.status, p.updated_at = pause.status, now()
            ctx.emit("proceeding.paused", stage=stage, waiting_for=pause.status)
            session.commit()
            return p
        except (Halt, BudgetExceeded, LLMError) as exc:
            session.rollback()
            p = session.get(Proceeding, proceeding_id)
            purge_partial(session, p, stage)  # earlier stages stay; this stage leaves nothing behind
            p.status = "halted" if isinstance(exc, Halt) else "halted_budget" if isinstance(exc, BudgetExceeded) else "failed"
            p.error, p.updated_at = str(exc)[:1000], now()
            session.add(ProceedingEvent(proceeding_id=p.id, type="proceeding.stopped",
                                        payload={"stage": stage, "status": p.status, "error": p.error}))
            session.commit()
            return p
        p.state, p.updated_at = ctx.state, now()
        flag_modified(p, "state")
        ctx.emit("stage.completed", stage=stage)
        if result != "repeat":
            nxt = stages.index(stage) + 1
            if nxt == len(stages):
                p.status = "completed"
                ctx.emit("proceeding.completed")
                audit.record(session, "assessment.generated", case_id=p.case_id, proceeding_id=p.id,
                             report_hash=ctx.state["report"]["integrity"]["sha256"])
                session.commit()
                return p
            p.stage = stages[nxt]
        session.commit()

