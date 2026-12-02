"""
Tests for Layer 2 LLDP, CDP, 802.1X EAPOL, and STP/PVST+ binary frame parsing using synthetic fixtures.
"""

import struct
from cirak.backend.lldp_cdp import LLDPCdpTest
from cirak.backend.network_detector import NetworkDetector
from cirak.core.models import TestStatus


def test_lldp_cdp_simulation():
    test = LLDPCdpTest(interface="eth0", simulate=True)
    res = test.run()

    assert res.status == TestStatus.PASSED
    assert bool(res.details["system_name"])
    assert bool(res.details["port_id"])
    assert isinstance(res.details["vlan_id"], int)


def test_parse_lldp_synthetic_frame_and_dot1q_vlan_unwrap():
    test = LLDPCdpTest(simulate=True)

    # TLV 1: Chassis ID (MAC subtype 4 — RFC 7042 documentation MAC)
    tlv1 = struct.pack("!H", (1 << 9) | 7) + b"\x04\x00\x00\x5e\x00\x53\x01"
    # TLV 2: Port ID (Interface alias subtype 1)
    tlv2 = struct.pack("!H", (2 << 9) | 7) + b"\x01port24"
    # TLV 5: System Name ("LAB-SW-01")
    sys_name = b"LAB-SW-01"
    tlv5 = struct.pack("!H", (5 << 9) | len(sys_name)) + sys_name
    tlv0 = b"\x00\x00"

    payload = tlv1 + tlv2 + tlv5 + tlv0
    parsed = test.parse_lldp_frame(payload)

    assert parsed is not None
    assert parsed.system_name == "LAB-SW-01"
    assert parsed.chassis_id == "00:00:5e:00:53:01"
    assert parsed.port_id == "port24"

    # Full 802.1Q tagged Ethernet LLDP frame (VLAN 120)
    dst_mac = b"\x01\x80\xc2\x00\x00\x0e"
    src_mac = b"\x00\x1e\xbd\xaa\xbb\xcc"
    dot1q_hdr = struct.pack("!HH", 0x8100, 120)
    eth_type = struct.pack("!H", 0x88CC)
    tagged_pkt = dst_mac + src_mac + dot1q_hdr + eth_type + payload

    wrapped_info = test._process_raw_packet("eth0", tagged_pkt)
    assert wrapped_info is not None
    assert wrapped_info.system_name == "LAB-SW-01"
    assert wrapped_info.vlan_id == 120


def test_parse_cdp_synthetic_frame():
    test = LLDPCdpTest(simulate=True)

    llc_snap = b"\xaa\xaa\x03\x00\x00\x0c\x20\x00"
    cdp_hdr = struct.pack("!BBH", 2, 180, 0)

    dev_id = b"SYNTH-SW-EDGE01"
    tlv_dev = struct.pack("!HH", 0x0001, 4 + len(dev_id)) + dev_id

    port_id = b"Ethernet0/12"
    tlv_port = struct.pack("!HH", 0x0003, 4 + len(port_id)) + port_id

    platform = b"Generic-Switch-24P"
    tlv_plat = struct.pack("!HH", 0x0006, 4 + len(platform)) + platform

    tlv_vlan = struct.pack("!HHH", 0x000A, 6, 100)

    payload = llc_snap + cdp_hdr + tlv_dev + tlv_port + tlv_plat + tlv_vlan
    parsed = test.parse_cdp_frame(payload, src_mac="00:1e:bd:10:20:30")

    assert parsed is not None
    assert parsed.protocol == "CDP"
    assert parsed.system_name == "SYNTH-SW-EDGE01"
    assert parsed.port_id == "Ethernet0/12"
    assert parsed.system_description == "Generic-Switch-24P"
    assert parsed.vlan_id == 100
    assert parsed.is_unauthorized_switch is False

    # Truncated CDP payload must safely return None
    assert test.parse_cdp_frame(b"\xaa\xaa\x03", src_mac="00:1e:bd:10:20:30") is None


def test_parse_eapol_nac_and_pvst_vlan():
    test = LLDPCdpTest(simulate=True)

    eapol_payload = b"\x02\x00\x00\x05\x01\x01\x00\x05\x01"
    nac_info = test.parse_eapol_nac_frame(eapol_payload, src_mac="00:1e:bd:11:22:33")
    assert nac_info is not None
    assert "802.1X NAC" in nac_info.protocol
    assert "Standart Ağ Cihazı" not in nac_info.system_name

    # PVST+ BPDU with trailing PVID TLV (VLAN 200 -> 0x00c8)
    pvst_payload = b"\xaa\xaa\x03\x00\x00\x0c\x01\x0b" + (b"\x00" * 35) + b"\x00\x00\x00\x02\x00\xc8"
    stp_info = test.parse_stp_bpdu(pvst_payload, src_mac="00:1e:bd:10:20:30", is_pvst=True)
    assert stp_info is not None
    assert stp_info.vlan_id == 200
    assert "PVST+" in stp_info.protocol


def test_ignore_local_cirak_self_packets():
    assert NetworkDetector.is_local_device(system_name="cirak") is True
    assert NetworkDetector.is_local_device(system_name="CIRAK.local") is True
    assert NetworkDetector.is_local_device(system_name="SYNTH-SW-EDGE01") is False

    test = LLDPCdpTest(simulate=True)
    dst_mac = b"\x01\x80\xc2\x00\x00\x0e"
    src_mac = b"\xdc\xa6\x32\x11\x22\x33"
    eth_type = struct.pack("!H", 0x88CC)
    tlv1 = struct.pack("!H", (1 << 9) | 7) + b"\x04\xdc\xa6\x32\x11\x22\x33"
    tlv2 = struct.pack("!H", (2 << 9) | 5) + b"\x05eth0"
    tlv5 = struct.pack("!H", (5 << 9) | 5) + b"cirak"
    tlv0 = b"\x00\x00"
    raw_pkt = dst_mac + src_mac + eth_type + tlv1 + tlv2 + tlv5 + tlv0

    assert test._process_raw_packet("eth0", raw_pkt) is None


def test_extract_model_and_software_and_soho_oui_detection():
    # 1. Generic 'runs on' description splitting without real hardware/IOS strings
    raw_lldpd_descr = "Switch-L2-24P runs on Network OS Software, Version 1.0-SYNTHETIC"
    model, sw_ver = NetworkDetector.extract_model_and_ios(raw_lldpd_descr)
    assert model == "Switch-L2-24P"
    assert "1.0-SYNTHETIC" in sw_ver

    # 2. CDP synthetic frame with both TLV 0x0005 (Software Version) and TLV 0x0006 (Platform)
    test = LLDPCdpTest(simulate=True)
    llc_snap = b"\xaa\xaa\x03\x00\x00\x0c\x20\x00"
    cdp_hdr = struct.pack("!BBH", 2, 180, 0)
    dev_id = b"SYNTH-SW-ACCESS"
    tlv_dev = struct.pack("!HH", 0x0001, 4 + len(dev_id)) + dev_id
    sw_raw = b"Network OS Software, Version 2.4-LAB"
    tlv_sw = struct.pack("!HH", 0x0005, 4 + len(sw_raw)) + sw_raw
    plat_raw = b"Switch-L2-24P"
    tlv_plat = struct.pack("!HH", 0x0006, 4 + len(plat_raw)) + plat_raw

    parsed = test.parse_cdp_frame(
        llc_snap + cdp_hdr + tlv_dev + tlv_sw + tlv_plat,
        src_mac="00:1e:bd:10:20:30",
    )
    assert parsed is not None
    assert parsed.system_description == "Switch-L2-24P"
    assert "2.4-LAB" in parsed.software_version

    # 3. Consumer SOHO router/switch OUI recognition flags unauthorized device
    vendor, is_unauth = NetworkDetector.identify_mac_vendor("b0:be:76:11:22:33")
    assert vendor != ""
    assert is_unauth is True
