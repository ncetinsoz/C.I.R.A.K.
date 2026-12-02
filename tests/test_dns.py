"""
Tests for Layer 7 DNS resolution in simulation and real socket lookup / error paths.
"""

import ipaddress
import socket
from cirak.backend.dns_test import DNSTest
from cirak.core.models import TestStatus


def test_dns_simulation():
    test = DNSTest(domain="example.edu", simulate=True)
    res = test.run()

    assert res.status == TestStatus.PASSED
    assert res.details["domain"] == "example.edu"
    ipaddress.IPv4Address(res.details["resolved_ip"])
    assert res.details["latency_ms"] > 0
    assert "example.edu" in res.summary


def test_dns_resolv_conf_fallback():
    test = DNSTest(domain="example.edu", simulate=False)
    servers = test.get_configured_dns_servers()
    assert isinstance(servers, list)
    assert len(servers) > 0


def test_dns_real_resolution_and_total_failure(monkeypatch):
    """Verify real gethostbyname resolution and confirm NXDOMAIN/unreachable returns FAILED."""
    monkeypatch.setattr(socket, "gethostbyname", lambda host: "198.51.100.53")
    ok_test = DNSTest(domain="example.edu", simulate=False)
    ok_res = ok_test.run()
    assert ok_res.status == TestStatus.PASSED
    assert ok_res.details["resolved_ip"] == "198.51.100.53"

    def _raise_gaierror(_host):
        raise socket.gaierror(-2, "Name or service not known")

    monkeypatch.setattr(socket, "gethostbyname", _raise_gaierror)
    fail_test = DNSTest(domain="offline.example.edu", simulate=False)
    fail_res = fail_test.run()
    assert fail_res.status == TestStatus.FAILED
    assert "error" in fail_res.details
