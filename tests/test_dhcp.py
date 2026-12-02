"""
Tests for Layer 3 DHCP binary frame construction, DHCPOFFER parsing, multi-offer Rogue DHCP detection,
L2/ARP server_mac="Bilinmiyor" honesty, and failure states.
"""

import ipaddress
import socket
import struct
from cirak.backend.dhcp import DHCPTest
from cirak.backend.network_detector import NetworkDetector
from cirak.core.models import TestStatus


def _build_synthetic_dhcp_offer(
    xid: int = 0x12345678,
    offered_ip: str = "192.0.2.50",
    server_id: str = "192.0.2.1",
    router: str = "192.0.2.1",
    subnet_mask: str = "255.255.255.0",
    dns_ip: str = "198.51.100.53",
    domain: str = "example.edu",
    lease_sec: int = 3600,
    include_server_id: bool = True,
) -> bytes:
    header = struct.pack(
        "!BBBBIHH4s4s4s4s16s64s128s4s",
        2,  # BOOTREPLY
        1,
        6,
        0,
        xid,
        0,
        0x8000,
        b"\x00" * 4,
        socket.inet_aton(offered_ip),
        socket.inet_aton(server_id),
        b"\x00" * 4,
        b"\x00\x00\x5e\x00\x53\x10" + (b"\x00" * 10),
        b"\x00" * 64,
        b"\x00" * 128,
        b"\x63\x82\x53\x63",
    )
    opts = bytearray()
    opts += b"\x35\x01\x02"  # Option 53: DHCPOFFER
    opts += b"\x01\x04" + socket.inet_aton(subnet_mask)
    opts += b"\x03\x04" + socket.inet_aton(router)
    opts += b"\x06\x04" + socket.inet_aton(dns_ip)
    dom_bytes = domain.encode("utf-8")
    opts += bytes([15, len(dom_bytes)]) + dom_bytes
    opts += b"\x33\x04" + struct.pack("!I", lease_sec)
    if include_server_id:
        opts += b"\x36\x04" + socket.inet_aton(server_id)
    opts += b"\xff"
    return header + bytes(opts)


def test_dhcp_simulation_authorized():
    test = DHCPTest(interface="eth0", approved_servers=["198.51.100.1"], simulate=True)
    res = test.run()

    assert res.status == TestStatus.PASSED
    ipaddress.IPv4Address(res.details["offered_ip"])
    assert res.details["is_rogue"] is False
    assert res.details["dhcp_responded"] is True
    assert len(res.details["offers"]) == 1


def test_build_dhcp_discover():
    test = DHCPTest(approved_servers=["192.0.2.1"])
    pkt = test._build_dhcp_discover(0x12345678)
    assert len(pkt) >= 240
    assert pkt[236:240] == b"\x63\x82\x53\x63"
    assert pkt[240:243] == b"\x35\x01\x01"


def test_parse_dhcp_offer_server_mac_honesty_and_malformed_rejection():
    test = DHCPTest(approved_servers=["192.0.2.1"])
    raw = _build_synthetic_dhcp_offer(
        offered_ip="192.0.2.50",
        server_id="192.0.2.1",
        router="192.0.2.1",
        dns_ip="198.51.100.53",
        domain="example.edu",
        lease_sec=7200,
    )
    # Without L2 source MAC, server_mac must NOT copy client chaddr; must be "Bilinmiyor"
    parsed_no_l2 = test._parse_dhcp_offer(raw, rtt_ms=6.4)
    assert parsed_no_l2 is not None
    assert parsed_no_l2.offered_ip == "192.0.2.50"
    assert parsed_no_l2.server_id == "192.0.2.1"
    assert parsed_no_l2.server_mac == "Bilinmiyor"
    assert parsed_no_l2.router == "192.0.2.1"
    assert parsed_no_l2.dns_servers == ["198.51.100.53"]
    assert parsed_no_l2.domain_name == "example.edu"
    assert parsed_no_l2.lease_time_sec == 7200

    # With true L2 Ethernet source MAC provided, server_mac reflects the real unicast MAC
    parsed_with_l2 = test._parse_dhcp_offer(raw, rtt_ms=6.4, l2_src_mac="00:00:5e:00:53:01")
    assert parsed_with_l2 is not None
    assert parsed_with_l2.server_mac == "00:00:5e:00:53:01"

    # Reject short packets, bad magic cookie, and missing Option 54 (Server Identifier)
    assert test._parse_dhcp_offer(b"\x00" * 100, 1.0) is None
    assert test._parse_dhcp_offer(b"\x00" * 245, 1.0) is None
    no_sid = _build_synthetic_dhcp_offer(include_server_id=False)
    assert test._parse_dhcp_offer(no_sid, 1.0) is None


def test_dhcp_live_multi_offer_rogue_detection(monkeypatch):
    """Verify simulate=False detects rogue offer even when primary offer[0] is authorized (has_rogue & offers list)."""

    class FakeUDPSocket:
        def __init__(self):
            self._xid = 0
            self._queue = []

        def setsockopt(self, *args):
            pass

        def bind(self, *args):
            pass

        def settimeout(self, *args):
            pass

        def setblocking(self, *args):
            pass

        def sendto(self, pkt, _addr):
            self._xid = struct.unpack("!I", pkt[4:8])[0]
            auth_offer = _build_synthetic_dhcp_offer(
                xid=self._xid,
                offered_ip="192.0.2.50",
                server_id="192.0.2.1",
                router="192.0.2.1",
                domain="example.edu",
            )
            rogue_offer = _build_synthetic_dhcp_offer(
                xid=self._xid,
                offered_ip="203.0.113.100",
                server_id="203.0.113.1",
                router="203.0.113.1",
                domain="rogue.example.net",
            )
            self._queue = [
                (auth_offer, ("192.0.2.1", 67)),
                (rogue_offer, ("203.0.113.1", 67)),
            ]

        def recvfrom(self, _bufsize):
            if self._queue:
                return self._queue.pop(0)
            raise socket.timeout()

        def close(self):
            pass

    def _fake_socket_factory(family, *_args, **_kwargs):
        if family == socket.AF_PACKET:
            raise PermissionError("raw socket disabled in unit test")
        return FakeUDPSocket()

    monkeypatch.setattr(socket, "socket", _fake_socket_factory)
    monkeypatch.setattr(NetworkDetector, "get_gateway_mac", lambda _ip: "")

    test = DHCPTest(interface="eth0", approved_servers=["192.0.2.1", "198.51.100.1"], simulate=False)
    res = test.run()
    assert res.status == TestStatus.WARNING
    assert res.details["is_rogue"] is True
    assert res.details["offers_count"] == 2
    assert len(res.details["offers"]) == 2
    assert "203.0.113.1" in res.details["rogue_servers"]
    assert "Yetkisiz DHCP" in res.summary


def test_dhcp_live_no_response_never_claims_clean(monkeypatch):
    """Verify simulate=False returns WARNING (if static IP exists) or FAILED (if no IP) when DHCP does not respond."""
    test = DHCPTest(interface="eth0", approved_servers=["192.0.2.1"], simulate=False)
    monkeypatch.setattr(test, "discover_dhcp_servers", lambda: [])

    # Case A: Interface already has IP, but DHCP did not respond -> WARNING & is_rogue=None
    monkeypatch.setattr(NetworkDetector, "get_ip_address_cidr", lambda _iface=None: "192.0.2.10/24")
    monkeypatch.setattr(NetworkDetector, "get_default_gateway", lambda: {"gateway": "192.0.2.1"})
    warn_res = test.run()
    assert warn_res.status == TestStatus.WARNING
    assert warn_res.details["dhcp_responded"] is False
    assert warn_res.details["is_rogue"] is None

    # Case B: No DHCP response and no IP on interface -> FAILED
    monkeypatch.setattr(NetworkDetector, "get_ip_address_cidr", lambda _iface=None: None)
    fail_res = test.run()
    assert fail_res.status == TestStatus.FAILED
    assert fail_res.details["dhcp_responded"] is False
