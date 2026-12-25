"""Retrieval beyond keyword overlap: legal issues, citations by number, what courts cite, named cases."""
import json
from datetime import date
from pathlib import Path

from ngj.legal_engine.models import Act, Provision
from ngj.legal_engine.search import issue_provisions, issues, search_provisions
from ngj.precedent_engine.corpus import search_judgments


def keys(hits):
    return [f"{h['act_key']}:{h['number']}" for h in hits]


def test_every_provision_in_the_lexicon_exists_in_the_corpus(session):
    corpus = {f"{k}:{n}" for k, n in session.query(Act.key, Provision.number).join(Provision.act)}
    lexicon = json.loads(Path("legal_data/lexicon/concepts.json").read_text())
    assert not [p for c in lexicon["concepts"] for p in c["provisions"] if p not in corpus]


def test_plain_words_reach_the_right_law(session):
    """None of these queries shares its key words with the provision it should find."""
    hits = search_provisions(session, "the seller refuses to refund my money for a defective product", k=10)
    assert "consumer-protection-act-2019:2" in keys(hits) and sum(h["act_key"] == "consumer-protection-act-2019" for h in hits) >= 3
    assert any(h["act_key"] == "sale-of-goods-act-1930" for h in hits)
    assert "legal issue" in hits[0]["matched_on"]
    assert "limitation-act-1963:5" in keys(search_provisions(session, "application for delay condonation in filing the appeal", k=5))
    assert "contract-act-1872:70" in keys(search_provisions(session, "claim in quantum meruit for extra work done", k=5))
    assert "specific-relief-act-1963:16" in keys(search_provisions(session, "plaintiff's readiness and willingness to pay the balance consideration", k=5))


def test_issues_are_named_and_an_unrelated_query_raises_none():
    assert issues("the builder delayed possession of the flat")[0][0].startswith("builder delay")
    assert issues("u/s 80 notice was not given")  # abbreviations are read
    assert issues("the weather was pleasant in the hills") == [] and issue_provisions("nothing legal here") == {}


def test_a_provision_cited_by_number_comes_first(session):
    hits = search_provisions(session, "whether earnest money can be forfeited under Section 74 of the Contract Act", k=5)
    assert keys(hits)[0] == "contract-act-1872:74" and "named in the query" in hits[0]["matched_on"]
    assert keys(search_provisions(session, "application u/s 5 of the Limitation Act", k=3))[0] == "limitation-act-1963:5"


def test_act_filter_still_binds_every_ranking(session):
    hits = search_provisions(session, "the seller refuses to refund my money for a defective product", ["limitation-act-1963"], k=5)
    assert hits and {h["act_key"] for h in hits} == {"limitation-act-1963"}


def test_what_courts_cite_informs_ranking_but_never_from_an_excluded_or_later_judgment(session):
    q = "forfeiture of earnest money as reasonable compensation where no loss is proved"
    assert "cited by courts on similar facts" in {w for h in search_provisions(session, q, k=10) for w in h["matched_on"]}
    long_ago = search_provisions(session, q, k=10, decided_before=date(1900, 1, 1))
    assert "cited by courts on similar facts" not in {w for h in long_ago for w in h["matched_on"]}


def test_a_named_case_comes_first_and_cited_cases_are_brought_in(session):
    hits = search_judgments(session, "what did Fateh Chand v. Balkishan Das decide about penalty clauses", k=5)
    assert hits[0]["key"] == "fateh-chand-1963" and "named in the query" in hits[0]["matched_on"]
    assert search_judgments(session, "the rule in [1964] 1 SCR 515", k=3)[0]["key"] == "fateh-chand-1963"
    hits = search_judgments(session, "forfeiture of earnest money reasonable compensation penalty section 74", k=8)
    assert len({h["key"] for h in hits}) == len(hits)                      # one page per judgment
    before = search_judgments(session, "Kailash Nath Associates v. Delhi Development Authority", decided_before=date(2015, 1, 9), k=5)
    assert "kailash-nath-2015" not in {h["key"] for h in before}           # naming a later case does not get round the cutoff
