import pytest

from app import create_app

VALID = {"city": "Lucknow", "aqi": 280, "commute": "two_wheeler", "commute_km": 8,
         "cooking": "lpg", "heating": "none", "exercise": "indoor", "household": ["elderly"]}


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return create_app().test_client()


def test_home_page_has_accessible_form(client):
    html = client.get("/").get_data(as_text=True)
    assert 'lang="en"' in html and 'for="city"' in html and "aria-live" in html


def test_valid_request_uses_rules_fallback(client):
    res = client.post("/api/advice", json=VALID)
    body = res.get_json()
    assert res.status_code == 200 and body["source"] == "rules" and body["actions"]


def test_llm_summary_is_used_when_available(client, monkeypatch):
    monkeypatch.setattr("app.routes.personalise_summary", lambda p, a: "Friendly summary.")
    body = client.post("/api/advice", json=VALID).get_json()
    assert body["source"] == "gemini" and body["summary"] == "Friendly summary."


@pytest.mark.parametrize("patch", [
    {"city": "<script>alert(1)</script>"}, {"city": ""}, {"aqi": 9999}, {"aqi": "abc"},
    {"commute": "rocket"}, {"household": ["alien"]}, {"commute_km": -5},
])
def test_invalid_input_rejected(client, patch):
    res = client.post("/api/advice", json={**VALID, **patch})
    assert res.status_code == 400 and "error" in res.get_json()


def test_non_json_rejected(client):
    assert client.post("/api/advice", data="nope").status_code == 400


def test_security_headers_present(client):
    res = client.get("/")
    assert "default-src 'self'" in res.headers["Content-Security-Policy"]
    assert res.headers["X-Content-Type-Options"] == "nosniff"


def test_rate_limit_kicks_in(client):
    codes = [client.post("/api/advice", json=VALID).status_code for _ in range(25)]
    assert 429 in codes
