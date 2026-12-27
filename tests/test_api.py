import json
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from main import app
from src.database import get_db
from src.middlewares.metricsMiddleware import MetricsMiddleware


def read_metrics(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.fixture
def client(monkeypatch):
    # Remove a latência simulada do TaskService
    monkeypatch.setattr("src.services.taskService.time.sleep", lambda _: None)
    yield TestClient(app)
    app.dependency_overrides.clear()


def use_database(url):
    def override():
        with Session(create_engine(url)) as session:
            yield session

    app.dependency_overrides[get_db] = override


def test_app_keeps_title_and_version():
    assert app.title == "API Metrics & Logging Producer"
    assert app.version == "1.0.0"


def test_tasks_endpoints(client):
    assert client.get("/api/v1/tasks/").status_code == 200
    assert client.post("/api/v1/tasks/", json={"title": "x"}).json()["title"] == "x"
    assert client.post("/api/v1/tasks/", json={}).status_code == 422


def test_health_check_ok_when_database_answers(client):
    use_database("sqlite://")

    response = client.get("/health-check")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_health_check_503_when_database_is_down(client):
    use_database("postgresql+psycopg2://user:secret@127.0.0.1:1/none")

    response = client.get("/health-check")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "disconnected"}


def test_request_is_recorded(client, metrics_log):
    client.get("/")

    (metric,) = read_metrics(metrics_log)
    assert metric["method"] == "GET"
    assert metric["path"] == "/"
    assert metric["status_code"] == 200
    assert metric["latency_ms"] >= 0
    assert metric["timestamp"].endswith("+00:00")


def test_unhandled_exception_is_recorded_as_500(metrics_log):
    broken_app = FastAPI()
    broken_app.add_middleware(MetricsMiddleware)

    @broken_app.get("/boom")
    def boom():
        raise RuntimeError("boom")

    response = TestClient(broken_app, raise_server_exceptions=False).get("/boom")

    assert response.status_code == 500
    (metric,) = read_metrics(metrics_log)
    assert (metric["path"], metric["status_code"]) == ("/boom", 500)


def test_other_loggers_do_not_write_to_metrics_log(metrics_log):
    logging.getLogger().warning("not a metric")
    logging.getLogger("httpx").warning("not a metric either")

    assert metrics_log.read_text() == ""
