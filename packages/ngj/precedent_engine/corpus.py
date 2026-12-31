"""Load judgment packs, build the citation graph, search, and verify case citations."""
import gzip
import hashlib
import json
import re
from datetime import date, datetime
from difflib import SequenceMatcher
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ngj.legal_engine import embeddings
from ngj.legal_engine.citations import SCR_PATTERN as _SCR
from ngj.legal_engine.citations import extract
from ngj.legal_engine.loader import LEGAL_DATA, PackIntegrityError
from ngj.legal_engine.local_embed import (
    LocalVectorCache,
    corpus_fingerprint,
    embed_corpus_passages,
    local_semantic_ranking,
    passage_key,
)
from ngj.legal_engine.search import BM25, rrf, tokens
from ngj.precedent_engine import structure
from ngj.precedent_engine.models import (
    Judgment,
    JudgmentHolding,
    JudgmentLink,
    JudgmentPage,
    JudgmentParagraph,
    Treatment,
)
from ngj.shared.config import get_settings

# Mirror-sourced text is not "officially verified": that label is reserved for a document a reviewer
# has compared with the court's own copy (recorded as a review).
STATUS_ALIASES = {"official_text_via_mirror": "mirror_sourced_official_reporter"}
RELIABLE = ("mirror_sourced_official_reporter", "mirror_sourced_court_copy", "officially_verified")
_INSC = re.compile(r"\b(\d{4})\s*[: ]?\s*INSC\s*[: ]?\s*(\d+)\b", re.IGNORECASE)
_TREATMENT = re.compile(r"\b(overrul\w+|per incuriam|no longer good law|impliedly overruled|stands? overruled|"
                        r"not (?:a )?good law|disapproved)\b", re.IGNORECASE)


def normalize_scr(text: str) -> str | None:
    """Any of the forms above -> '1964 1 SCR 515' / '1993 SUPP 3 SCR 615'. A missing volume is read as 1."""
    m = _SCR.search(text)
    if not m:
        return None
    year, before, after, page = m.groups()
    around = f"{before} {after}"
    volume = re.search(r"\d{1,2}", around)
    supp = "SUPP " if "supp" in around.lower() else ""
    return f"{year} {supp}{volume.group(0) if volume else '1'} SCR {page}"


def normalize_insc(text: str) -> str | None:
    m = _INSC.search(text)
    return f"{m.group(1)} INSC {int(m.group(2))}" if m else None


def load_judgments(session: Session, root: Path = LEGAL_DATA) -> int:
    # One lock file per source (Supreme Court reports, High Court copies, manual imports).
    packs: dict[str, dict] = {}
    for lock_path in sorted((root / "manifests").glob("judgments*.lock.json")):
        packs |= json.loads(lock_path.read_text())["packs"]
    loaded = 0
    pending_treatments: dict[str, list[dict]] = {}
    for key, meta in packs.items():
        if meta.get("gz"):
            body = gzip.decompress((root / "judgments" / f"{key}.json.gz").read_bytes()).decode()
        else:
            body = (root / "judgments" / f"{key}.json").read_text()
        digest = hashlib.sha256(body.encode()).hexdigest()
        if digest != meta["sha256"]:
            raise PackIntegrityError(f"{key}: judgment pack does not match lock file")
        existing = session.scalar(select(Judgment).where(Judgment.key == key))
        if existing and existing.pack_sha256 == digest:
            continue
        if existing:
            session.delete(existing)
            session.flush()
        p = json.loads(body)
        mentions = []
        for page in p["pages"]:
            for m in _TREATMENT.finditer(page["text"]):
                snippet = re.sub(r"\s+", " ", page["text"][max(0, m.start() - 160): m.end() + 160])
                mentions.append({"scr_page": page["scr_page"], "term": m.group(1).lower(), "snippet": snippet})
        page_list = [(pg["scr_page"], pg["text"]) for pg in p["pages"]]
        head = structure.headnote(page_list) if "Supreme Court" in p["court"] else {"summary": "", "holdings": [], "treatments": []}
        pending_treatments[key] = head["treatments"]
        if not p.get("petitioner") and re.search(r"\s+V[Ss]\.?\s+", p["title"]):  # court copies give only "A Vs B (case no.)"
            left, right = re.split(r"\s+V[Ss]\.?\s+", re.sub(r"\s*\([^()]*\)\s*$", "", p["title"]), maxsplit=1)
            p["petitioner"], p["respondent"] = left.strip() or None, right.strip() or None
        session.add(Judgment(
            key=key, title=p["title"], petitioner=p["petitioner"], respondent=p["respondent"],
            citation=normalize_scr(p["citation"] or "") or p["citation"],
            neutral_citation=normalize_insc(p["neutral_citation"] or "") or p["neutral_citation"],
            cnr=p["cnr"], court=p["court"], decision_date=date.fromisoformat(p["decision_date"]),
            disposal_nature=p["disposal_nature"], bench=p["bench"], bench_strength=p["bench_strength"],
            seed_topic=p.get("seed_topic"), source=p["source"], pdf_sha256=p["pdf_sha256"],
            verification_status=STATUS_ALIASES.get(p["verification_status"], p["verification_status"]),
            treatment_mentions=mentions[:60],
            paragraphs=[JudgmentParagraph(number=x.number, ordinal=x.ordinal, page=x.page, start=x.start, text=x.text)
                        for x in structure.paragraphs(page_list)],
            holdings=([JudgmentHolding(ordinal=0, kind="reporter_headnote_summary", text=head["summary"])] if head["summary"] else [])
            + [JudgmentHolding(ordinal=i, kind="reporter_headnote_holding", text=h["text"], report_pages=h["report_pages"])
               for i, h in enumerate(head["holdings"], 1)],
            retrieved_at=datetime.fromisoformat(p["retrieved_at"]), pack_sha256=digest,
            pages=[JudgmentPage(scr_page=pg["scr_page"], text=pg["text"]) for pg in p["pages"]],
        ))
        loaded += 1
    session.flush()
    if loaded:
        _rebuild_links(session)
        _rebuild_treatments(session, pending_treatments)
    session.commit()
    return loaded


def _rebuild_treatments(session: Session, from_headnotes: dict[str, list[dict]]) -> None:
    """Treatment notes printed in the reporter's headnote ("..., relied on."), linked to a corpus
    judgment only when the citation itself resolves. Unreviewed until a reviewer confirms."""
    by_key = {j.key: j for j in session.scalars(select(Judgment))}
    by_citation = {j.citation: j.id for j in by_key.values() if j.citation}
    for key, notes in from_headnotes.items():
        citing = by_key[key]
        session.query(Treatment).filter(Treatment.citing_id == citing.id).delete()
        for n in notes:
            # scanned reports often print the volume "1" as "l" or "I"
            readable = re.sub(r"([\])])\s*[lI]\s+(?=S\.?\s?C\.?\s?R)", r"\1 1 ", n["cited_text"])
            cited = by_citation.get(normalize_scr(readable) or "")
            if cited == citing.id:
                continue
            session.add(Treatment(citing_id=citing.id, cited_id=cited, cited_text=n["cited_text"], treatment=n["treatment"],
                                  passage=n["passage"], source="reporter_headnote"))


def _rebuild_links(session: Session) -> None:
    session.query(JudgmentLink).delete()
    by_citation = {j.citation: j.id for j in session.scalars(select(Judgment)) if j.citation}
    for j in session.scalars(select(Judgment)):
        seen = set()
        for page in j.pages:
            for m in _SCR.finditer(page.text):
                cited = normalize_scr(m.group(0))
                if cited and cited != j.citation and cited not in seen:
                    seen.add(cited)
                    session.add(JudgmentLink(citing_id=j.id, cited_citation=cited, cited_id=by_citation.get(cited),
                                             scr_page=page.scr_page))


def find_by_citation(session: Session, text: str) -> Judgment | None:
    if (c := normalize_scr(text)) and (j := session.scalar(select(Judgment).where(Judgment.citation == c))):
        return j
    if c := normalize_insc(text):
        return session.scalar(select(Judgment).where(Judgment.neutral_citation == c))
    return None


_cache: tuple[tuple, BM25, dict] | None = None


def _index(session: Session) -> tuple[BM25, dict]:
    global _cache
    stamp = tuple(session.execute(select(func.count(JudgmentPage.id), func.max(JudgmentPage.id))).one())
    if _cache is None or _cache[0] != stamp:
        rows = session.execute(select(JudgmentPage.id, JudgmentPage.judgment_id, JudgmentPage.text)).all()
        _cache = (stamp, BM25({i: tokens(text) for i, _, text in rows}), {i: j for i, j, _ in rows})
    return _cache[1], _cache[2]


_PARTIES = re.compile(r"\b([A-Z][\w.&'-]+(?: [A-Z][\w.&'-]+){0,3}) (?:v|vs|versus)\.? ([A-Z][\w.&'-]+)")


def named_in(session: Session, query: str) -> list[int]:
    """Judgments the query names outright: by report or neutral citation, or as "X v. Y"."""
    found = [j.id for c in extract(query) if c.kind == "case" and (j := find_by_citation(session, c.raw))]
    for first, second in _PARTIES.findall(query):
        a, b = first.split()[-1].lower(), second.lower()
        for i, title in session.execute(select(Judgment.id, Judgment.title)):
            m = re.search(rf"\b{re.escape(a)}\W+v(?:s|ersus)?\.?\s+(?:m/s\.?\s+)?([\w.&'-]+)", title.lower())
            # reports are scanned: "BALKLSHAN" for "Balkishan" still has to match
            if m and SequenceMatcher(None, m.group(1), b).ratio() >= 0.8:
                found.append(i)
    return list(dict.fromkeys(found))


def search_judgments(session: Session, query: str, *, decided_before: date | None = None,
                     exclude_keys: set[str] = frozenset(), k: int = 8) -> list[dict]:
    """The best-matching page of each judgment. Judgments are ranked by their best page (BM25),
    fused with the earlier corpus judgments that the leading matches themselves cite, and a
    judgment named in the query comes first. `decided_before` and `exclude_keys` are applied
    before any ranking, so a historical replay sees only what existed before the target decision."""
    index, page_to_judgment = _index(session)
    allowed_judgments = {j.id: j for j in session.scalars(select(Judgment))
                         if j.key not in exclude_keys and (decided_before is None or j.decision_date < decided_before)}
    allowed_pages = {p for p, j in page_to_judgment.items() if j in allowed_judgments}
    hits = index.search(query, allowed_pages, 300)
    # Hosted semantic (requires NGJ_EMBED_MODEL + a built cache).
    hosted_texts = dict(session.execute(select(JudgmentPage.id, JudgmentPage.text).where(JudgmentPage.id.in_(allowed_pages or [0]))).all()) \
        if get_settings().embed_model else {}
    meaning = embeddings.semantic_ranking(query, {i: embeddings.passage_key(t) for i, t in hosted_texts.items()}, k * 6)
    # Local semantic over judgment pages (requires NGJ_LOCAL_EMBED_MODEL + a built cache).
    meaning_local = []
    if get_settings().local_embed_model and allowed_pages:
        page_rows = session.execute(
            select(JudgmentPage.id, JudgmentPage.text).where(JudgmentPage.id.in_(allowed_pages))).all()
        page_texts = {pid: t for pid, t in page_rows}
        page_keys = {pid: passage_key(t) for pid, t in page_texts.items()}
        cache = LocalVectorCache(get_settings().local_embed_model,
                                 corpus_fp=corpus_fingerprint())
        embed_corpus_passages([page_texts[pid] for pid in page_texts],
                              get_settings().local_embed_model, cache, list(page_keys.values()))
        meaning_local = local_semantic_ranking(query, page_keys, k * 6,
                                               get_settings().local_embed_model,
                                               corpus_fp=corpus_fingerprint())
    # Combine hosted and local semantic rankings by fusing them, then fuse with BM25.
    semantic_ids = []
    if meaning:
        semantic_ids += [i for i, _ in meaning]
    if meaning_local:
        # meaning_local returns page ids only (local_semantic_ranking returns ids).
        semantic_ids += list(meaning_local)
    if semantic_ids:
        # Deduplicate preserving order: first occurrence wins.
        seen = set()
        semantic_ids = [i for i in semantic_ids if not (i in seen or seen.add(i))]
        hits = embeddings.fuse([i for i, _ in hits], [(i, 1.0) for i in semantic_ids], k=300)
    best_page: dict[int, int] = {}
    for page_id, _ in hits:
        best_page.setdefault(page_to_judgment[page_id], page_id)
    by_text = list(best_page)
    cited: dict[int, float] = {}   # what the ten leading matches cite; only allowed judgments cite or are cited here
    for rank, jid in enumerate(by_text[:10]):
        for target in session.scalars(select(JudgmentLink.cited_id).where(JudgmentLink.citing_id == jid, JudgmentLink.cited_id.is_not(None))):
            if target in allowed_judgments and target != jid:
                cited[target] = cited.get(target, 0.0) + 1 / (rank + 1)
    named = [i for i in named_in(session, query) if i in allowed_judgments]
    scores = dict(rrf([by_text, sorted(cited, key=lambda i: -cited[i])]))
    order = named + [i for i in scores if i not in named]
    out = []
    for jid in order[:k]:
        j = allowed_judgments[jid]
        page_id = best_page.get(jid) or next(iter(i for i, _ in index.search(query, {p for p, x in page_to_judgment.items() if x == jid}, 1)), None)
        page = session.get(JudgmentPage, page_id) if page_id else session.scalar(select(JudgmentPage).where(JudgmentPage.judgment_id == jid))
        out.append({"score": round(scores.get(jid, 1.0), 3), **summary(j), "scr_page": page.scr_page,
                    "excerpt": re.sub(r"\s+", " ", page.text)[:700],
                    "matched_on": [w for w, yes in (("named in the query", jid in named), ("wording", jid in best_page),
                                                    ("cited by a leading match", jid in cited)) if yes]})
    return out


def summary(j: Judgment) -> dict:
    return {"key": j.key, "title": j.title, "citation": j.citation, "neutral_citation": j.neutral_citation,
            "court": j.court, "decision_date": j.decision_date.isoformat(), "bench": j.bench,
            "bench_strength": j.bench_strength, "verification_status": j.verification_status,
            "source": j.source.get("origin"), "pdf_sha256": j.pdf_sha256}
