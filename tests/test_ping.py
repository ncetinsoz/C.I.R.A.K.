"""
Tests for Layer 3 Ping and Gateway ARP resolution in simulation and real parsing / error modes.
"""

import subprocess
from cirak.backend.network_detector import NetworkDetector
from cirak.backend.ping import PingTest
from cirak.core.models import TestStatus


def test_ping_simulation():
    test = PingTest(target_ip="192.0.2.1", simulate=True)
    res = test.run()

    assert res.status == TestStatus.PASSED
    assert res.details["gateway"] == "192.0.2.1"
    assert len(res.details["mac"].split(":")) == 6
    assert res.details["latency_ms"] >= 0
    assert res.details["packet_loss_pct"] == 0.0


def test_ping_arp_mac_retrieval():
    test = PingTest(simulate=True)
    mac = test.get_mac_from_arp("192.0.2.1")
    assert len(mac.split(":")) == 6


def test_ping_real_output_parsing_and_failure_states(monkeypatch):
    """Verify real ping stdout parsing and confirm 100% packet loss / missing gateway return FAILED."""
    # 1. Missing default gateway -> FAILED
    monkeypatch.setattr(NetworkDetector, "get_default_gateway", lambda: None)
    no_gw = PingTest(target_ip=None, interface="eth0", simulate=False).run()
    assert no_gw.status == TestStatus.FAILED

    # 2. Successful ping output parsing
    ok_stdout = (
        "PING 192.0.2.1 (192.0.2.1) 56(84) bytes of data.\n"
        "--- 192.0.2.1 ping statistics ---\n"
        "4 packets transmitted, 4 received, 0% packet loss, time 3004ms\n"
        "rtt min/avg/max/mdev = 0.850/1.750/2.400/0.310 ms\n"
    )
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args[0], 0, stdout=ok_stdout, stderr=""),
    )
    monkeypatch.setattr(NetworkDetector, "get_gateway_mac", lambda _ip: "00:1e:bd:00:00:01")

    ok_res = PingTest(target_ip="192.0.2.1", interface="lo", simulate=False).run()
    assert ok_res.status == TestStatus.PASSED
    assert ok_res.details["latency_ms"] == 1.75
    assert ok_res.details["packet_loss_pct"] == 0.0
    assert ok_res.details["mac"] == "00:1e:bd:00:00:01"

    # 3. 100% packet loss -> FAILED (never fake PASSED)
    fail_stdout = (
        "PING 192.0.2.1 (192.0.2.1) 56(84) bytes of data.\n"
        "--- 192.0.2.1 ping statistics ---\n"
        "4 packets transmitted, 0 received, 100% packet loss, time 3050ms\n"
    )
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args[0], 1, stdout=fail_stdout, stderr=""),
    )
    fail_res = PingTest(target_ip="192.0.2.1", interface="lo", simulate=False).run()
    assert fail_res.status == TestStatus.FAILED
    assert fail_res.details["packet_loss_pct"] == 100.0
