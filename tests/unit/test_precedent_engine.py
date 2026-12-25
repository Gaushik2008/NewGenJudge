from datetime import date

import pytest
from sqlalchemy import select

from ngj.precedent_engine import authority
from ngj.precedent_engine.corpus import find_by_citation, normalize_insc, normalize_scr, search_judgments
from ngj.precedent_engine.escr import parse_bench
from ngj.precedent_engine.models import Judgment


def J(session, key):
    return session.scalar(select(Judgment).where(Judgment.key == key))


@pytest.mark.parametrize("raw,norm", [
    ("[2017] 3 S.C.R. 153", "2017 3 SCR 153"), ("[2017] 3 SCR 153", "2017 3 SCR 153"),
    ("[1993] SUPP. 3 S.C.R. 615", "1993 SUPP 3 SCR 615"), ("[1993] Supp (3) SCR 615", "1993 SUPP 3 SCR 615"),
    ("(2017) 14 SCC 80", None),
])
def test_scr_citation_normalisation(raw, norm):
    assert normalize_scr(raw) == norm


def test_neutral_citation_normalisation():
    assert normalize_insc("2017 INSC 338") == normalize_insc("2017:INSC:338") == normalize_insc("2017INSC338") == "2017 INSC 338"


def test_seed_judgments_match_official_metadata(session):
    j = J(session, "energy-watchdog-2017")
    assert (j.citation, j.neutral_citation, j.decision_date) == ("2017 3 SCR 153", "2017 INSC 338", date(2017, 4, 11))
    assert j.court == "Supreme Court of India" and j.verification_status == "mirror_sourced_official_reporter"
    assert len(j.pdf_sha256) == 64 and j.pages[0].scr_page == 153 and j.pages[-1].scr_page == 213
    assert "force majeure" in " ".join(p.text for p in j.pages).lower()
    k = J(session, "kailash-nath-2015")
    assert k.bench_strength == 2 and "section 74" in " ".join(p.text for p in k.pages).lower()


def test_citations_resolve_only_to_real_reports(session):
    assert find_by_citation(session, "[2017] 3 SCR 153").key == "energy-watchdog-2017"
    assert find_by_citation(session, "2015 INSC 22").key == "kailash-nath-2015"
    assert find_by_citation(session, "[2031] 4 SCR 1") is None
    assert find_by_citation(session, "2031 INSC 4") is None


def test_citation_graph_links_real_citations(session, client):
    # Kailash Nath (2015) discusses Fateh Chand [1964] 1 SCR 515 and Maula Bux [1970] 1 SCR 928.
    body = client.get("/legal/judgments/kailash-nath-2015").json()
    linked = {c["in_corpus"] for c in body["cites"] if c["in_corpus"]}
    assert {"fateh-chand-1963", "maula-bux-1969"} <= linked
    assert "kailash-nath-2015" in {c["key"] for c in client.get("/legal/judgments/fateh-chand-1963").json()["cited_by"]}


def test_search_respects_temporal_cutoff_and_exclusion(session):
    q = "forfeiture of earnest money reasonable compensation penalty section 74"
    everything = {h["key"] for h in search_judgments(session, q, k=8)}
    assert "kailash-nath-2015" in everything
    before_2015 = search_judgments(session, q, decided_before=date(2015, 1, 9), k=8)
    assert before_2015 and all(h["decision_date"] < "2015-01-09" for h in before_2015)
    assert "kailash-nath-2015" not in {h["key"] for h in before_2015}
    without = search_judgments(session, q, exclude_keys={"fateh-chand-1963"}, k=8)
    assert "fateh-chand-1963" not in {h["key"] for h in without}
    assert all(h["scr_page"] and h["citation"] for h in everything and search_judgments(session, q, k=3))


def test_supreme_court_decisions_bind_and_flags_are_raised(session):
    a = authority.classify(J(session, "kailash-nath-2015"))
    assert a.status == "binding" and "Article 141" in a.basis and "Only the ratio binds" in a.basis
    assert "shall be binding on all courts within the territory of India" in a.basis   # quoted from the corpus, not from memory
    unknown = authority.classify(J(session, "fateh-chand-1963"))
    assert unknown.status == "binding" and any("Bench strength could not be read" in f for f in unknown.flags)
    old_statute = authority.classify(J(session, "lucknow-development-authority-1993"))
    assert any("Consumer Protection Act, 1986" in f for f in old_statute.flags) and old_statute.requires_review


def test_larger_bench_prevails_and_newer_does_not_win_by_date(session):
    two, three = J(session, "vidya-drolia-2019"), J(session, "vidya-drolia-2020")
    r = authority.prevails(two, three)
    assert r["prevails"] == "vidya-drolia-2020" and "whichever came later" in r["reason"]
    # equal benches: the later one does NOT prevail; it is a conflict for a larger bench
    r = authority.prevails(J(session, "pioneer-urban-2019"), J(session, "imperia-structures-2020"))
    assert r["prevails"] is None and r["status"] == "conflicting" and r["requires_review"]
    r = authority.prevails(J(session, "fateh-chand-1963"), three)
    assert r["prevails"] is None and r["status"] == "uncertain"


def test_unverified_text_is_never_binding(session):
    j = J(session, "maula-bux-1969")
    session.expunge(j)
    j.verification_status = "unchecked_upload"
    assert authority.classify(j).status == "unverified"


def test_only_reviewed_treatments_change_status(session, monkeypatch):
    j = J(session, "suraj-lamp-2009")
    assert authority.classify(j).status == "binding"
    monkeypatch.setattr(authority, "verified_treatments", lambda: {"suraj-lamp-2009": {
        "status": "superseded", "basis": "Test entry.", "reviewed_by": "test"}})
    assert authority.classify(j).status == "superseded"


@pytest.mark.parametrize("text,names", [
    ("[A.K. SIKRI AND ROHINTON FALI NARIMAN, JJ.]", ["A.K. SIKRI", "ROHINTON FALI NARIMAN"]),
    ("[N.V. RAMANA, SANJIV KHANNA AND KRISHNA MURARI, JJ.]", ["N.V. RAMANA", "SANJIV KHANNA", "KRISHNA MURARI"]),
    ("no coram line here", []),
])
def test_bench_line_parsing(text, names):
    assert parse_bench(text) == names


def test_judgment_api(client):
    assert client.get("/legal/judgments/ram-lal-v-state-2031").status_code == 404
    page = client.get("/legal/judgments/energy-watchdog-2017/pages/153").json()
    assert page["citation"] == "2017 3 SCR 153" and len(page["text"]) > 200
    assert client.get("/legal/judgments/energy-watchdog-2017/pages/9999").status_code == 404
    battle = client.get("/legal/judgments/vidya-drolia-2019/versus/vidya-drolia-2020").json()
    assert battle["if_they_conflict"]["prevails"] == "vidya-drolia-2020"
    t = client.get("/legal/timeline?on=2016-01-01").json()
    assert {a["act_key"]: a["status"] for a in t["acts"]}["bsa-2023"] == "not_commenced"
    assert all(j["decision_date"] <= "2016-01-01" for j in t["judgments_decided_by_then"]) and t["judgments_decided_later"] > 0
    c = client.get("/legal/corpus").json()
    assert c["acts"] == 22 and c["provisions"] == 1882 and c["constitutional_articles"] == 13 and c["judgments"] >= 20
    r = client.post("/legal/citations/verify", json={"text": "See [2017] 3 SCR 153 and [2031] 1 SCR 5."}).json()
    assert [(x["status"], x["act_key"]) for x in r] == [("verified", "energy-watchdog-2017"), ("not_in_corpus", None)]


def test_a_paragraph_reporting_counsel_is_not_treated_as_what_the_court_found(session):
    from ngj.debate_engine.schemas import JudgmentRef
    from ngj.debate_engine.validate import Corpus, check_passage
    from ngj.precedent_engine.models import Judgment, JudgmentParagraph
    from ngj.precedent_engine.structure import passage_role
    assert passage_role("Learned counsel for the appellant submitted that the clause was a penalty.") == "party_submission"
    assert passage_role("We are of the view that the forfeiture was not justified.") == "judicial_finding"
    assert passage_role("It was contended that time was of the essence, but we are unable to accept this.") == "unclassified"   # both cues: not guessed
    assert passage_role("I respectfully disagree with the view taken by my learned brother.") == "separate_or_dissenting_opinion"
    assert passage_role("The agreement was executed on 12 March 1990.") == "unclassified"
    para, key = next((p, k) for p, k in session.execute(select(JudgmentParagraph, Judgment.key).join(Judgment, Judgment.id == JudgmentParagraph.judgment_id))
                     if passage_role(p.text) == "party_submission")
    problems = check_passage(Corpus(session), JudgmentRef(key=key, paragraph=para.number))
    assert any("what a party argued" in x for x in problems)
