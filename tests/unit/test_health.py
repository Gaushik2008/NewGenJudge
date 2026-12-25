def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_ready_checks_database(client):
    body = client.get("/ready").json()
    assert body["status"] == "ready"
    assert body["llm_provider"] == "mock"
