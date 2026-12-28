"""The API as the browser tests run it: the per-address rate limits are switched off, because the
whole suite registers and starts runs from one address. The backend's own tests cover the limits."""
import os

from ngj_api import auth, proceedings
from ngj_api.main import app

for limit in (auth._limit, proceedings._start_limit):
    app.dependency_overrides[limit] = lambda: None


# Symbolic mode needs readings to show. The deterministic mock cannot read, so for the browser tests the two element
# readers are scripted: who is bound and the agreement are established on a real passage of an admitted document, the
# two readers differ on E2 and the third reading matches neither, so one condition is left for human review.
from ngj.agents.mock_script import default_script
from ngj.agents.provider import MockProvider
from ngj.orchestration import runner


def _script(agent, schema, ctx):
    # only the symbolic engine's schemas: the debate has its own schema called Challenges, which the default script answers
    if schema.__module__ != "ngj.symbolic.engine" or schema.__name__ not in ("ConditionReadings", "ElementReview", "Challenges"):
        return default_script(agent, schema, ctx)
    doc = next(e for e in ctx["view"]["evidence"] if e["other_side_stance"] == "admitted")
    if schema.__name__ == "Challenges":      # B argues its answer D1 on real words and discloses what goes against it; A argues on words that are nowhere
        words = " ".join(doc["text"].split()[:6])
        return {"items": [{"id": "D1", "should_be": "established", "passage": words if agent == "Advocate B" else "words that are not in the record", "why": "scripted"}]
                if agent == "Advocate B" else [{"id": "E1", "should_be": "disputed", "passage": "words that are not in the record", "why": "scripted"}],
                "adverse": [{"id": "E1", "passage": words}] if agent == "Advocate B" else []}
    yes = {"status": "established", "extent": "whole", "source": f"#{doc['id']}", "passage": " ".join(doc["text"].split()[:6])}
    e2 = {"ElementReader": yes, "ElementReviewJudge": {"status": "not_established", "extent": "none"}}.get(agent, {"status": "unknown", "extent": "none"})
    rule = ctx["rule"]
    return {"items": [{"id": x["id"], **(yes if x["id"] in ("P1", "E1") else e2 if x["id"] == "E2" else {"status": "not_established", "extent": "none"})}
                      for x in [*rule.get("capacity", []), *rule["elements"], *rule["defences"]]]}


if os.environ.get("NGJ_LLM_PROVIDER", "mock") == "mock":      # the provider-failure tests start this app with a real, unreachable provider
    runner.get_provider = lambda: MockProvider(_script)
