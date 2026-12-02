"""
Tests for Dual-Stream SpeedTestEngine and IPerfRunner zero-estimation honesty on failure.
"""

import subprocess
from cirak.backend.iperf_runner import IPerfRunner
from cirak.backend.network_detector import NetworkDetector
from cirak.backend.speed_test import DualSpeedTestReport, SpeedTestEngine


def test_speed_test_simulation():
    engine = SpeedTestEngine(
        internal_url="http://example.edu",
        external_url="http://example.org",
        simulate=True,
    )
    report = engine.run_test()

    assert isinstance(report, DualSpeedTestReport)
    assert report.internal.download_mbps > 50.0
    assert report.external.download_mbps > 30.0
    assert report.internal.latency_ms > 0
    assert report.external.latency_ms > 0
    assert report.internal.http_status == 200
    assert report.external.http_status == 200
    assert "İç Ağ" in report.internal.target_name
    assert "Dış Ağ" in report.external.target_name


def test_speed_test_zero_estimation_when_no_iperf_or_stream(monkeypatch):
    """Verify simulate=False reports 0.0 Mbps and 'Ölçülemedi (iPerf3 Hedefi Yok)' without synthetic estimation."""
    engine = SpeedTestEngine(
        internal_url="http://example.edu",
        external_url="http://example.org",
        external_fallback_url="",
        interface="eth0",
        simulate=False,
    )
    monkeypatch.setattr(engine, "_ping_host", lambda _host: (0.0, 0.0, 100.0))
    monkeypatch.setattr(engine, "_try_iperf3", lambda _host: 0.0)
    monkeypatch.setattr(engine, "_multi_stream_http_detailed", lambda *_args, **_kwargs: (0.0, 0, 0))
    monkeypatch.setattr(NetworkDetector, "get_default_gateway", lambda: None)

    report = engine.run_test()
    assert report.internal.download_mbps == 0.0
    assert report.internal.http_status == 0
    assert report.internal.status_desc == "Ölçülemedi (iPerf3 Hedefi Yok)"
    assert report.external.download_mbps == 0.0
    assert report.external.http_status == 0


def test_iperf_runner_never_fabricates_success_on_failure(monkeypatch):
    """Verify IPerfRunner returns success=False and 0.0 Mbps when iperf3 is missing or fails."""
    empty_runner = IPerfRunner(server_ip="", simulate=False)
    res_empty = empty_runner.run_test()
    assert res_empty["success"] is False
    assert res_empty["throughput_mbps"] == 0.0

    monkeypatch.setattr("shutil.which", lambda _b: None)
    missing_bin = IPerfRunner(server_ip="192.0.2.1", simulate=False).run_test()
    assert missing_bin["success"] is False
    assert missing_bin["throughput_mbps"] == 0.0

    monkeypatch.setattr("shutil.which", lambda _b: "/usr/bin/iperf3")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **_kw: subprocess.CompletedProcess(cmd, 1, stdout='{"error":"unable to connect"}', stderr=""),
    )
    err_res = IPerfRunner(server_ip="192.0.2.1", duration_sec=2, simulate=False).run_test()
    assert err_res["success"] is False
    assert err_res["throughput_mbps"] == 0.0
