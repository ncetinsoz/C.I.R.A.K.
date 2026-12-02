"""
Tests for Layer 1 Physical Link diagnostic test including unknown speed WARNING state.
"""

from cirak.backend.network_detector import NetworkDetector
from cirak.backend.physical_link import PhysicalLinkTest
from cirak.core.models import TestStatus


def test_physical_link_simulation():
    test = PhysicalLinkTest(interface="eth0", simulate=True)
    res = test.run()

    assert res.name == "1. Fiziksel Link"
    assert res.status == TestStatus.PASSED
    assert res.details["speed_mbps"] == 1000
    assert "Full Duplex" in res.details["duplex"]
    assert res.details["carrier"] is True
    assert res.details["interface"] == "eth0"


def test_physical_link_nonexistent_interface():
    test = PhysicalLinkTest(interface="nonexistent_eth99", simulate=False)
    res = test.run()

    assert res.name == "1. Fiziksel Link"
    assert res.status == TestStatus.FAILED
    assert "Kablo takılı değil veya link yok" in res.summary


def test_physical_link_unknown_speed_emits_warning(monkeypatch):
    """Verify carrier=True with unknown/0 speed emits WARNING ('Hız Bilinmiyor') instead of fake 1000 Mbps."""
    monkeypatch.setattr(NetworkDetector, "get_carrier", lambda _i=None: True)
    monkeypatch.setattr(NetworkDetector, "get_speed_duplex", lambda _i=None: (0, "Bilinmiyor"))
    monkeypatch.setattr(NetworkDetector, "get_packet_stats", lambda _i=None: (100, 100, 1, 1))

    test = PhysicalLinkTest(interface="eth0", simulate=False)
    res = test.run()
    assert res.status == TestStatus.WARNING
    assert res.details["speed_mbps"] == 0
    assert "Hız Bilinmiyor" in res.summary
