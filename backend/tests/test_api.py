"""API, model lifecycle, and privacy/CORS tests for FastAPI endpoints (Phase 3)."""

import logging
from fastapi.testclient import TestClient

import main
from knowledge import DOMAIN_LABELS

SAMPLE_INPUT = (
    "We need a website where people can register, submit complaints and track "
    "their applications. It should be fast, secure and support a large number of users."
)


def _make_fake_classifier(calls_counter: dict[str, int] | None = None):
    def _classify(text: str, candidate_labels: list[str], multi_label: bool = False):
        if calls_counter is not None:
            calls_counter["classify_calls"] = calls_counter.get("classify_calls", 0) + 1
        if not multi_label and candidate_labels == DOMAIN_LABELS:
            return {
                "labels": ["complaint or service portal", "other software"],
                "scores": [0.81, 0.12],
            }
        return {
            "labels": ["a feature the system must provide", "performance"],
            "scores": [0.85, 0.25],
        }

    return _classify


# ---------------------------------------------------------------------------
# A. Health endpoint
# ---------------------------------------------------------------------------


def test_health_returns_true_when_model_loaded(monkeypatch):
    monkeypatch.setattr(main, "load_classifier", lambda model_name: _make_fake_classifier())
    with TestClient(main.app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "model_loaded": True}


def test_health_returns_false_when_model_unavailable(monkeypatch):
    def failing_loader(model_name: str):
        raise RuntimeError("Simulated load failure")

    monkeypatch.setattr(main, "load_classifier", failing_loader)
    with TestClient(main.app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "model_loaded": False}


# ---------------------------------------------------------------------------
# B. Analyze endpoint
# ---------------------------------------------------------------------------


def test_analyze_valid_description_returns_200_and_expected_structure(monkeypatch):
    monkeypatch.setattr(main, "load_classifier", lambda model_name: _make_fake_classifier())
    with TestClient(main.app) as client:
        response = client.post("/api/analyze", json={"description": SAMPLE_INPUT})
        assert response.status_code == 200
        data = response.json()
        expected_keys = {
            "domain",
            "requirements",
            "hidden_requirements",
            "missing",
            "ambiguities",
            "risks",
            "questions",
            "readiness_score",
            "summary",
        }
        assert set(data.keys()) == expected_keys
        assert 0 <= data["readiness_score"] <= 100


def test_analyze_under_20_chars_returns_422(monkeypatch):
    monkeypatch.setattr(main, "load_classifier", lambda model_name: _make_fake_classifier())
    with TestClient(main.app) as client:
        response = client.post("/api/analyze", json={"description": "Too short."})
        assert response.status_code == 422


def test_analyze_over_5000_chars_returns_422(monkeypatch):
    monkeypatch.setattr(main, "load_classifier", lambda model_name: _make_fake_classifier())
    with TestClient(main.app) as client:
        response = client.post("/api/analyze", json={"description": "a" * 5001})
        assert response.status_code == 422


def test_analyze_whitespace_only_or_trimmed_too_short_returns_422(monkeypatch):
    monkeypatch.setattr(main, "load_classifier", lambda model_name: _make_fake_classifier())
    with TestClient(main.app) as client:
        resp_ws = client.post("/api/analyze", json={"description": " " * 30})
        assert resp_ws.status_code == 422
        resp_padded = client.post("/api/analyze", json={"description": "   short   "})
        assert resp_padded.status_code == 422


def test_analyze_returns_503_when_model_unavailable(monkeypatch):
    def failing_loader(model_name: str):
        raise RuntimeError("Simulated load failure")

    monkeypatch.setattr(main, "load_classifier", failing_loader)
    with TestClient(main.app) as client:
        response = client.post("/api/analyze", json={"description": SAMPLE_INPUT})
        assert response.status_code == 503
        assert "unavailable" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# C. Model lifecycle
# ---------------------------------------------------------------------------


def test_model_loaded_once_at_startup_and_reused_across_requests(monkeypatch):
    load_count = {"count": 0}
    fake_clf = _make_fake_classifier()

    def counting_loader(model_name: str):
        load_count["count"] += 1
        return fake_clf

    monkeypatch.setattr(main, "load_classifier", counting_loader)
    with TestClient(main.app) as client:
        assert load_count["count"] == 1
        r1 = client.post("/api/analyze", json={"description": SAMPLE_INPUT})
        r2 = client.post("/api/analyze", json={"description": SAMPLE_INPUT})
        assert r1.status_code == 200
        assert r2.status_code == 200
        assert load_count["count"] == 1
        assert main.app.state.classifier is fake_clf


def test_model_not_loaded_at_module_import_time():
    # Outside a lifespan context, app.state should not hold a loaded classifier.
    assert getattr(main.app.state, "model_loaded", False) is False
    assert getattr(main.app.state, "classifier", None) is None


# ---------------------------------------------------------------------------
# D. Privacy and CORS
# ---------------------------------------------------------------------------


def test_user_description_is_not_logged(monkeypatch, caplog):
    secret_text = "Confidential client brief for internal complaint portal."
    monkeypatch.setattr(main, "load_classifier", lambda model_name: _make_fake_classifier())
    with caplog.at_level(logging.DEBUG):
        with TestClient(main.app) as client:
            response = client.post("/api/analyze", json={"description": secret_text})
            assert response.status_code == 200

    assert secret_text not in caplog.text


def test_cors_allows_configured_origin_and_blocks_others(monkeypatch):
    monkeypatch.setattr(main, "load_classifier", lambda model_name: _make_fake_classifier())
    with TestClient(main.app) as client:
        allowed = client.options(
            "/api/analyze",
            headers={
                "Origin": main.FRONTEND_ORIGIN,
                "Access-Control-Request-Method": "POST",
            },
        )
        assert allowed.headers.get("access-control-allow-origin") == main.FRONTEND_ORIGIN

        disallowed = client.options(
            "/api/analyze",
            headers={
                "Origin": "http://evil.example.com",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert "access-control-allow-origin" not in disallowed.headers
