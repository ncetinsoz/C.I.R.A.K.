"""
Tests for Layer 2/3 raw AF_PACKET DHCP frame construction (DHCPDISCOVER & DHCPINFORM),
RFC 1071 IPv4 checksums, 802.1Q VLAN L2 frame draining, DHCPOFFER/DHCPACK parsing,
multi-offer Rogue DHCP detection, L2/ARP server_mac="Bilinmiyor" honesty, and failure states.
"""

import ipaddress
import select
import socket
import struct
from cirak.backend.dhcp import DHCPTest
from cirak.backend.network_detector import NetworkDetector
from cirak.core.models import TestStatus


def _build_synthetic_dhcp_offer(
    xid: int = 0x12345678,
    offered_ip: str = "192.0.2.50",
    client_ip: str = "0.0.0.0",
    relay_ip: str = "0.0.0.0",
    server_id: str = "192.0.2.1",
    router: str = "192.0.2.1",
    subnet_mask: str = "255.255.255.0",
    dns_ip: str = "198.51.100.53",
    domain: str = "example.edu",
    lease_sec: int = 3600,
    msg_type: int = 2,  # 2 = DHCPOFFER, 5 = DHCPACK, 6 = DHCPNAK
    op: int = 2,        # 2 = BOOTREPLY, 1 = BOOTREQUEST
    include_server_id: bool = True,
) -> bytes:
    header = struct.pack(
        "!BBBBIHH4s4s4s4s16s64s128s4s",
        op,
        1,
        6,
        0,
        xid,
        0,
        0x8000,
        socket.inet_aton(client_ip),
        socket.inet_aton(offered_ip),
        socket.inet_aton(server_id),
        socket.inet_aton(relay_ip),
        b"\x00\x00\x5e\x00\x53\x10" + (b"\x00" * 10),
        b"\x00" * 64,
        b"\x00" * 128,
        b"\x63\x82\x53\x63",
    )
    opts = bytearray()
    opts += bytes([53, 1, msg_type])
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


def _wrap_l2_server_dhcp_reply(
    dhcp_payload: bytes,
    src_mac_str: str = "00:00:5e:00:53:01",
    dst_mac_str: str = "ff:ff:ff:ff:ff:ff",
    src_ip: str = "192.0.2.1",
    dst_ip: str = "255.255.255.255",
    vlan_id: int = 0,
) -> bytes:
    src_mac = bytes(int(x, 16) for x in src_mac_str.split(":"))
    dst_mac = bytes(int(x, 16) for x in dst_mac_str.split(":"))
    if vlan_id > 0:
        eth_hdr = dst_mac + src_mac + struct.pack("!HHH", 0x8100, vlan_id, 0x0800)
    else:
        eth_hdr = dst_mac + src_mac + struct.pack("!H", 0x0800)

    udp_len = 8 + len(dhcp_payload)
    udp_hdr = struct.pack("!HHHH", 67, 68, udp_len, 0)
    ip_total = 20 + udp_len
    ip_raw = struct.pack(
        "!BBHHHBBH4s4s",
        0x45,
        0x00,
        ip_total,
        0x1111,
        0,
        64,
        17,
        0,
        socket.inet_aton(src_ip),
        socket.inet_aton(dst_ip),
    )
    csum = DHCPTest._ipv4_checksum(ip_raw)
    ip_hdr = ip_raw[:10] + struct.pack("!H", csum) + ip_raw[12:]
    return eth_hdr + ip_hdr + udp_hdr + dhcp_payload


def test_dhcp_simulation_authorized():
    test = DHCPTest(interface="eth0", approved_servers=["198.51.100.1"], simulate=True)
    res = test.run()

    assert res.status == TestStatus.PASSED
    ipaddress.IPv4Address(res.details["offered_ip"])
    assert res.details["is_rogue"] is False
    assert res.details["dhcp_responded"] is True
    assert len(res.details["offers"]) == 1


def test_build_dhcp_discover_inform_and_l2_rfc1071_frame(monkeypatch):
    monkeypatch.setattr(NetworkDetector, "get_mac_address", lambda _i=None: "00:00:5e:00:53:10")
    test = DHCPTest(interface="eth0", approved_servers=["192.0.2.1"])

    # 1. Raw DHCPDISCOVER + L2 Ethernet/IPv4/UDP encapsulation
    disc = test._build_dhcp_discover(0x12345678)
    assert len(disc) >= 248
    assert disc[236:240] == b"\x63\x82\x53\x63"
    assert disc[240:243] == b"\x35\x01\x01"  # Option 53 = 1 (DHCPDISCOVER)
    assert disc[243:246] == b"\x3d\x07\x01"  # Option 61 (Client-Identifier)

    frame_disc = test._build_l2_dhcp_frame(disc, src_ip="0.0.0.0", dst_ip="255.255.255.255")
    assert frame_disc[0:6] == b"\xff\xff\xff\xff\xff\xff"
    assert frame_disc[6:12] == b"\x00\x00\x5e\x00\x53\x10"
    assert struct.unpack("!H", frame_disc[12:14])[0] == 0x0800
    ip_hdr = frame_disc[14:34]
    # Valid RFC 1071 IPv4 header checksum evaluates to 0 over the 20-byte header
    assert DHCPTest._ipv4_checksum(ip_hdr) == 0
    src_port, dst_port, udp_len, _ = struct.unpack("!HHHH", frame_disc[34:42])
    assert (src_port, dst_port) == (68, 67)
    assert udp_len == 8 + len(disc)

    # 2. Raw DHCPINFORM (Option 53 = 8, ciaddr = client IP) + RFC 1071 checksum
    inf = test._build_dhcp_inform(0x87654321, "192.0.2.10")
    assert socket.inet_ntoa(inf[12:16]) == "192.0.2.10"
    assert inf[240:243] == b"\x35\x01\x08"
    frame_inf = test._build_l2_dhcp_frame(inf, src_ip="192.0.2.10", dst_ip="255.255.255.255")
    assert DHCPTest._ipv4_checksum(frame_inf[14:34]) == 0


def test_drain_l2_dhcp_frames_untagged_and_8021q_vlan(monkeypatch):
    """Verify _drain_l2_dhcp_frames decodes untagged & 802.1Q VLAN UDP 67->68 replies and skips PACKET_OUTGOING."""
    monkeypatch.setattr(NetworkDetector, "get_local_mac_addresses", lambda: {"00:00:5e:00:53:10"})

    offer1 = _build_synthetic_dhcp_offer(xid=0xAABBCCDD, offered_ip="192.0.2.50", server_id="192.0.2.1")
    offer2 = _build_synthetic_dhcp_offer(xid=0xAABBCCDD, offered_ip="203.0.113.80", server_id="203.0.113.1")

    f_outgoing = _wrap_l2_server_dhcp_reply(offer1, src_mac_str="00:00:5e:00:53:01", src_ip="192.0.2.1")
    f_untagged = _wrap_l2_server_dhcp_reply(offer1, src_mac_str="00:00:5e:00:53:01", src_ip="192.0.2.1")
    f_vlan100 = _wrap_l2_server_dhcp_reply(
        offer2, src_mac_str="00:00:5e:00:53:02", src_ip="203.0.113.1", vlan_id=100
    )

    class _FakeRawSock:
        def __init__(self):
            self._pkts = [
                (f_outgoing, ("eth0", 0x0800, 4)),  # PACKET_OUTGOING == 4 -> ignored
                (f_untagged, ("eth0", 0x0800, 0)),
                (f_vlan100, ("eth0", 0x8100, 0)),
            ]

        def recvfrom(self, _n):
            if self._pkts:
                return self._pkts.pop(0)
            raise BlockingIOError()

    mac_map = {}
    captured = DHCPTest._drain_l2_dhcp_frames(_FakeRawSock(), mac_map)
    assert len(captured) == 2
    assert captured[0][0] == "192.0.2.1" and captured[0][1] == "00:00:5e:00:53:01"
    assert captured[1][0] == "203.0.113.1" and captured[1][1] == "00:00:5e:00:53:02"
    assert mac_map["203.0.113.1"] == "00:00:5e:00:53:02"


def test_parse_dhcp_offer_server_mac_honesty_and_malformed_rejection(monkeypatch):
    monkeypatch.setattr(DHCPTest, "_lookup_arp_mac", classmethod(lambda cls, _ip: "Bilinmiyor"))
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

    # With true L2 Ethernet source MAC on local subnet (giaddr == 0.0.0.0), server_mac uses L2 MAC
    parsed_with_l2 = test._parse_dhcp_offer(raw, rtt_ms=6.4, l2_src_mac="00:00:5e:00:53:01")
    assert parsed_with_l2 is not None
    assert parsed_with_l2.server_mac == "00:00:5e:00:53:01"

    # When relayed (giaddr != 0.0.0.0), L2 source MAC belongs to the relay router, not the remote DHCP server
    relayed = _build_synthetic_dhcp_offer(offered_ip="192.0.2.50", relay_ip="192.0.2.1", server_id="198.51.100.1")
    parsed_relayed = test._parse_dhcp_offer(relayed, rtt_ms=5.0, l2_src_mac="00:00:5e:00:53:01")
    assert parsed_relayed is not None
    assert parsed_relayed.server_mac == "Bilinmiyor"

    # Reject BOOTREQUEST (op == 1), DHCPNAK (msg_type == 6), short packets, bad cookie, missing Option 54
    assert test._parse_dhcp_offer(_build_synthetic_dhcp_offer(op=1), 1.0) is None
    assert test._parse_dhcp_offer(_build_synthetic_dhcp_offer(msg_type=6), 1.0) is None
    assert test._parse_dhcp_offer(b"\x00" * 100, 1.0) is None
    assert test._parse_dhcp_offer(b"\x00" * 245, 1.0) is None
    assert test._parse_dhcp_offer(_build_synthetic_dhcp_offer(include_server_id=False), 1.0) is None


def test_af_packet_dhcpdiscover_to_dhcpinform_ack_fallback(monkeypatch):
    """Verify AF_PACKET falls back from unanswered DHCPDISCOVER to DHCPINFORM and parses DHCPACK."""
    monkeypatch.setattr(NetworkDetector, "get_local_mac_addresses", lambda: {"00:00:5e:00:53:10"})
    monkeypatch.setattr(NetworkDetector, "get_mac_address", lambda _i=None: "00:00:5e:00:53:10")
    monkeypatch.setattr(NetworkDetector, "get_ip_address_cidr", lambda _i=None: "192.0.2.10/24")

    class _FakeAFPacketSock:
        def __init__(self):
            self.sent_msg_types = []
            self._rx_queue = []

        def bind(self, _addr):
            pass

        def setblocking(self, _flag):
            pass

        def send(self, raw_frame: bytes):
            dhcp_body = raw_frame[42:]
            xid = struct.unpack("!I", dhcp_body[4:8])[0]
            msg_type = dhcp_body[242]
            self.sent_msg_types.append(msg_type)
            # Only reply to DHCPINFORM (Option 53 == 8) with a unicast DHCPACK (Option 53 == 5)
            if msg_type == 8:
                ack_payload = _build_synthetic_dhcp_offer(
                    xid=xid,
                    offered_ip="0.0.0.0",
                    client_ip="192.0.2.10",
                    server_id="192.0.2.1",
                    msg_type=5,
                )
                l2_ack = _wrap_l2_server_dhcp_reply(
                    ack_payload,
                    src_mac_str="00:00:5e:00:53:01",
                    dst_mac_str="00:00:5e:00:53:10",
                    src_ip="192.0.2.1",
                    dst_ip="192.0.2.10",
                )
                self._rx_queue.append((l2_ack, ("eth0", 0x0800, 0)))

        def recvfrom(self, _bufsize):
            if self._rx_queue:
                return self._rx_queue.pop(0)
            raise BlockingIOError()

        def close(self):
            pass

    fake_l2 = _FakeAFPacketSock()
    monkeypatch.setattr(socket, "socket", lambda *_a, **_kw: fake_l2)
    monkeypatch.setattr(
        select,
        "select",
        lambda rlist, _w, _x, _timeout=0.0: (rlist if fake_l2._rx_queue else [], [], []),
    )

    test = DHCPTest(interface="eth0", timeout_sec=0.15, approved_servers=["192.0.2.1"], simulate=False)
    res = test.run()
    assert fake_l2.sent_msg_types == [1, 8]  # DHCPDISCOVER (1) -> DHCPINFORM (8)
    assert res.status == TestStatus.PASSED
    assert res.details["offered_ip"] == "192.0.2.10"
    assert res.details["server_id"] == "192.0.2.1"
    assert res.details["server_mac"] == "00:00:5e:00:53:01"
    assert res.details["is_rogue"] is False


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
            raise PermissionError("raw socket disabled in fallback test")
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
