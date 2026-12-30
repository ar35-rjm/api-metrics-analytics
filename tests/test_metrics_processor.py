import json

import pytest
from fastapi.testclient import TestClient

from main import app
from src.config import settings
from src.etl import metricsProcessor
from src.etl.metricsProcessor import MetricsProcessor


def metric(path="/", status_code=200, latency_ms=10.0):
    return json.dumps({
        "timestamp": "2026-01-01T00:00:00.000+00:00",
        "method": "GET",
        "path": path,
        "status_code": status_code,
        "latency_ms": latency_ms,
        "client_ip": "127.0.0.1",
    })


def test_reads_what_the_middleware_writes(metrics_log):
    client = TestClient(app)
    client.get("/")
    client.get("/")
    client.get("/missing")

    processor = MetricsProcessor(str(metrics_log))
    kpis = processor.calculate_kpis(processor.process_and_clean()).set_index("path")

    assert kpis.loc["/", "total_requests"] == 2
    assert kpis.loc["/", "error_count"] == 0
    assert kpis.loc["/missing", "error_count"] == 1


def test_kpi_values(tmp_path):
    log = tmp_path / "metrics.log"
    log.write_text("\n".join([metric(latency_ms=10), metric(latency_ms=30, status_code=500)]))

    processor = MetricsProcessor(str(log))
    (row,) = processor.calculate_kpis(processor.process_and_clean()).to_dict("records")

    assert row == {
        "path": "/",
        "method": "GET",
        "avg_latency_ms": 20.0,
        "total_requests": 2,
        "error_count": 1,
    }


def test_truncated_line_is_skipped_with_a_warning(tmp_path, caplog):
    log = tmp_path / "metrics.log"
    log.write_text(metric() + "\n\n" + metric()[:40])

    df = MetricsProcessor(str(log)).process_and_clean()

    assert len(df) == 1
    assert "1 linha(s)" in caplog.text


def test_empty_log_gives_empty_kpis(tmp_path):
    log = tmp_path / "metrics.log"
    log.write_text("")

    processor = MetricsProcessor(str(log))

    assert processor.calculate_kpis(processor.process_and_clean()).empty


def test_main_writes_csv(metrics_log, tmp_path, monkeypatch):
    metrics_log.write_text(metric() + "\n")
    csv = tmp_path / "out" / "kpis.csv"
    monkeypatch.setattr(settings, "KPIS_CSV_PATH", str(csv))

    metricsProcessor.main()

    assert csv.read_text().splitlines() == [
        "path,method,avg_latency_ms,total_requests,error_count",
        "/,GET,10.0,1,0",
    ]


def test_main_without_log_exits_with_message(tmp_path, monkeypatch):
    missing = str(tmp_path / "missing.log")
    monkeypatch.setattr(metricsProcessor, "MetricsProcessor", lambda: MetricsProcessor(missing))

    with pytest.raises(SystemExit, match="missing.log"):
        metricsProcessor.main()
