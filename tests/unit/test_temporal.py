import json
from datetime import date
from pathlib import Path

import pytest

from ngj.legal_engine import registry
from ngj.legal_engine.models import Act
from ngj.temporal_engine import engine as T

SCENARIOS = [json.loads(line) for line in Path("benchmarks/temporal/scenarios.jsonl").read_text().splitlines()]


def test_the_frozen_set_has_at_least_200_scenarios_including_the_observed_failure():
    assert len(SCENARIOS) >= 200
    assert sum(1 for s in SCENARIOS if s.get("observed_failure")) == 1


@pytest.mark.parametrize("s", SCENARIOS, ids=lambda s: f"{s['id']}-{s['kind']}")
def test_temporal_scenario(s, session):
    kind = s["kind"]
    if kind in ("parse", "convention"):
        m = next(m for m in T.parse_dates(s["text"]) if m.raw == s["raw"])
        assert m.value == s["value"] and m.ambiguous == s["ambiguous"]
        assert m.raw in s["text"]                                   # the original is preserved verbatim
        if "alternative" in s:
            assert m.alternative == s["alternative"]
        if "problem" in s:
            assert m.problem == s["problem"]
    elif kind == "invalid":
        found = T.parse_dates(s["text"])
        assert all(m.value is None for m in found) and any(m.problem == "invalid_date" for m in found)
    elif kind == "two_digit_year":
        (m,) = T.parse_dates(s["text"])
        assert m.value is None and m.problem == "two_digit_year" and m.ambiguous
    elif kind == "no_date":
        assert T.parse_dates(s["text"]) == []
    elif kind == "role":
        (m,) = T.parse_dates(s["text"])
        assert m.role == s["role"]
    elif kind == "scrub":
        cleaned, problems = T.scrub_dates(s["text"], T.known_dates(s["record"]))
        assert len(problems) == len(s["removed"])
        for raw in s["removed"]:
            assert raw not in cleaned and any(repr(raw) in p for p in problems)
        if not s["removed"]:
            assert cleaned == s["text"]
    elif kind == "limitation":
        r = T.limitation(date.fromisoformat(s["cause"]), years=s["years"], months=s["months"], days=s["days"],
                         today=date.fromisoformat(s["today"]))
        assert (r["last_day"], r["status"]) == (s["last_day"], s["status"]) and r["requires_review"]
    elif kind == "limitation_future":
        r = T.limitation(date.fromisoformat(s["cause"]), years=s["years"], today=date.fromisoformat(s["today"]))
        assert r["status"] == "cause_of_action_in_future" and r["last_day"] is None
    elif kind == "eligibility":
        assert T.precedent_eligible(date.fromisoformat(s["decided"]), date.fromisoformat(s["as_of"])) is s["eligible"]
    elif kind == "commencement":
        act = session.query(Act).filter_by(key=s["act"]).one()
        assert registry.status_on(act, date.fromisoformat(s["on"]))["status"] == s["status"]
    elif kind == "transitional_evidence_law":
        r = registry.evidence_law_for(session, date.fromisoformat(s["proceeding_started"]))
        assert (r["act_key"], r["requires_review"]) == (s["act_key"], s["requires_review"])
    else:
        raise AssertionError(f"unknown scenario kind {kind}")


def test_timeline_orders_events_and_asks_about_unclear_dates():
    docs = [{"id": 1, "title": "Contract", "text": "AGREEMENT dated 15/01/2026."},
            {"id": 2, "title": "Receipt", "text": "Advance received on 20 December 2025."},
            {"id": 3, "title": "Invoice", "text": "Payment due by 15 March 2026."},
            {"id": 4, "title": "Reminder", "text": "Notice sent 03/04/2026."},
            {"id": 5, "title": "Second invoice", "text": "Payable on or before 30/04/2026."}]
    t = T.timeline(docs, dispute_date=date(2026, 6, 1))
    assert [e["date"] for e in t.events] == sorted(e["date"] for e in t.events)
    assert any("03/04/2026" in c and "could also be 2026-03-04" in c for c in t.clarifications)
    assert any("before the earliest execution date" in c for c in t.contradictions)
    assert any("Different due dates" in c for c in t.contradictions)
    assert any("does not appear in any document" in c for c in t.clarifications)
    assert all(e["raw"] in docs[e["evidence_id"] - 1]["text"] for e in t.events)
