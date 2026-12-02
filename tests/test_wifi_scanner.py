"""
Tests for Wi-Fi Scanner, pure-Python SNMPv2c BER codec, and RFC 5227 ARP Conflict Detector.
All fixtures strictly use RFC 5737 / RFC 2606 synthetic values.
"""

import os
import socket
import subprocess
from cirak.backend.arp_conflict import ARPConflictDetector, ARPConflictReport
from cirak.backend.network_detector import NetworkDetector
from cirak.backend.snmp_client import SNMPClient, SNMPSwitchReport
from cirak.backend.wifi_scanner import WiFiScanReport, WiFiScanner


def test_wifi_scanner_simulation():
    scanner = WiFiScanner(simulate=True)
    report = scanner.scan()

    assert isinstance(report, WiFiScanReport)
    assert report.total_aps >= 5
    assert report.count_24ghz >= 1
    assert report.count_5ghz >= 1
    assert report.best_24ghz_channel in (1, 6, 11)
    assert report.connected_ssid is not None

    ap0 = report.access_points[0]
    assert ap0.ssid != ""
    assert ":" in ap0.bssid
    assert ap0.signal_dbm < 0
    assert ap0.band in ("2.4 GHz", "5 GHz")


def test_wifi_real_iw_scan_parsing_and_channel_congestion(monkeypatch):
    """Verify real 'iw dev wlan0 scan' parser extracts 2.4/5 GHz APs, security modes, and best channel."""
    synthetic_iw_dump = (
        "BSS 00:00:5e:00:53:01(on wlan0)\n"
        "\tfreq: 2412\n"
        "\tsignal: -46.00 dBm\n"
        "\tSSID: eduroam\n"
        "\tRSN:\t * Version: 1\n"
        "\t\t * Authentication suites: IEEE 802.1X\n"
        "BSS 00:00:5e:00:53:02(on wlan0)\n"
        "\tfreq: 2437\n"
        "\tsignal: -62.00 dBm\n"
        "\tSSID: Lab-Guest-24\n"
        "\tRSN:\t * Version: 1\n"
        "\t\t * Authentication suites: PSK\n"
        "BSS 00:00:5e:00:53:03(on wlan0)\n"
        "\tfreq: 5180\n"
        "\tsignal: -51.00 dBm\n"
        "\tSSID: Campus-5G\n"
        "\tRSN:\t * Version: 1\n"
        "\t\t * Authentication suites: SAE\n"
    )

    monkeypatch.setattr("shutil.which", lambda b: f"/usr/sbin/{b}" if b == "iw" else None)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kw: subprocess.CompletedProcess(
            cmd,
            0,
            stdout=synthetic_iw_dump if "scan" in cmd else "",
            stderr="",
        ),
    )
    monkeypatch.setattr(NetworkDetector, "get_ip_address_cidr", lambda _iface=None: "192.0.2.25/24")

    scanner = WiFiScanner(interface="wlan0", simulate=False)
    monkeypatch.setattr(scanner, "_ensure_wlan_up", lambda: None)
    report = scanner.scan()

    assert report.total_aps == 3
    assert report.count_24ghz == 2
    assert report.count_5ghz == 1
    # Channels 1 and 6 have 1 AP each, so channel 11 has 0 APs and must be selected
    assert report.best_24ghz_channel == 11
    sec_by_ssid = {ap.ssid: ap.security for ap in report.access_points}
    assert "802.1X" in sec_by_ssid["eduroam"]
    assert sec_by_ssid["Lab-Guest-24"] == "WPA2-PSK"
    assert sec_by_ssid["Campus-5G"] == "WPA3-SAE"


def test_wifi_connect_8021x_wpa2_and_real_failure(monkeypatch):
    scanner = WiFiScanner(simulate=True)

    # 1. Generic RFC 2606 eduroam 802.1X EAP-TTLS + PAP
    ok_edu, msg_edu = scanner.connect_network(
        ssid="eduroam",
        auth_mode="eap",
        identity="user@example.edu",
        password="secretPassword123",
        eap_method="ttls",
        phase2_auth="pap",
    )
    assert ok_edu is True
    assert "eduroam" in msg_edu
    assert "802.1X" in msg_edu

    # 2. Missing identity/password or short WPA2 passphrase must fail cleanly
    ok_fail, _ = scanner.connect_network(ssid="eduroam", auth_mode="eap", identity="", password="")
    assert ok_fail is False
    ok_short_psk, _ = scanner.connect_network(ssid="Campus-Lab-WiFi", auth_mode="psk", password="short")
    assert ok_short_psk is False

    # 3. WPA2-PSK connection in simulation
    ok_psk, msg_psk = scanner.connect_network(
        ssid="Campus-Lab-WiFi",
        auth_mode="psk",
        password="StrongPassword2026",
    )
    assert ok_psk is True
    assert "Campus-Lab-WiFi" in msg_psk

    # 4. Real mode (simulate=False) with no nmcli/wpa_cli available must return False (no fake connection)
    real_scanner = WiFiScanner(simulate=False)
    monkeypatch.setattr(real_scanner, "_ensure_wlan_up", lambda: None)
    monkeypatch.setattr("shutil.which", lambda _b: None)
    ok_real, _ = real_scanner.connect_network(
        ssid="Campus-Lab-WiFi",
        auth_mode="psk",
        password="StrongPassword2026",
    )
    assert ok_real is False

    # 5. Verify nmcli 802.1X invocation uses passwd-file and NEVER exposes plaintext password in argv
    recorded_cmds = []

    def _spy_run(cmd, **_kwargs):
        recorded_cmds.append(list(cmd))
        if "add" in cmd:
            return subprocess.CompletedProcess(cmd, 0, stdout="added", stderr="")
        if "up" in cmd:
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="no hw")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr("shutil.which", lambda b: "/usr/bin/nmcli" if b == "nmcli" else None)
    monkeypatch.setattr(subprocess, "run", _spy_run)
    secret_pw = "TopSecret8021xPass!"
    real_scanner.connect_network(
        ssid="eduroam",
        auth_mode="eap",
        identity="user@example.edu",
        password=secret_pw,
        domain_suffix_match="radius.example.edu",
    )
    assert len(recorded_cmds) >= 2
    for argv in recorded_cmds:
        assert secret_pw not in argv
    assert any("passwd-file" in argv for argv in recorded_cmds)
    assert any("connection.autoconnect" in argv and "no" in argv for argv in recorded_cmds)


def test_snmp_client_ber_roundtrip_and_unreachable_failure(monkeypatch):
    # 1. Pure-Python ASN.1 BER OID encoding/decoding roundtrip
    oid = "1.3.6.1.2.1.1.5.0"
    encoded = SNMPClient._encode_oid(oid)
    decoded = SNMPClient._decode_oid(encoded[2:])
    assert decoded == oid

    # 2. Construct synthetic SNMPv2c GetResponse packet and parse varbinds
    vb_sysname = SNMPClient._encode_tlv(
        0x30,
        SNMPClient._encode_oid(SNMPClient.OID_SYS_NAME) + SNMPClient._encode_tlv(0x04, b"SYNTH-SW-01"),
    )
    vb_temp = SNMPClient._encode_tlv(
        0x30,
        SNMPClient._encode_oid(SNMPClient.OID_CISCO_TEMP_1) + SNMPClient._encode_integer(39),
    )
    vbl = SNMPClient._encode_tlv(0x30, vb_sysname + vb_temp)
    pdu_body = (
        SNMPClient._encode_integer(1002)
        + SNMPClient._encode_integer(0)
        + SNMPClient._encode_integer(0)
        + vbl
    )
    resp_pkt = SNMPClient._encode_tlv(
        0x30,
        SNMPClient._encode_integer(1)
        + SNMPClient._encode_tlv(0x04, b"public")
        + SNMPClient._encode_tlv(0xA2, pdu_body),
    )
    parsed_vbs = dict(SNMPClient.parse_snmp_response(resp_pkt))
    assert parsed_vbs[SNMPClient.OID_SYS_NAME] == "SYNTH-SW-01"
    assert parsed_vbs[SNMPClient.OID_CISCO_TEMP_1] == 39

    # 3. Simulated query structure check
    sim_rep = SNMPClient(target_ip="192.0.2.2", community="public", simulate=True).query_switch()
    assert isinstance(sim_rep, SNMPSwitchReport)
    assert sim_rep.reachable is True
    assert sim_rep.total_ports >= 6

    # 4. Real mode (simulate=False) empty IP and UDP timeout must return reachable=False
    empty_rep = SNMPClient(target_ip="", community="public", simulate=False).query_switch()
    assert empty_rep.reachable is False

    class _TimeoutUDPSock:
        def settimeout(self, _t):
            pass

        def sendto(self, *_args):
            pass

        def recvfrom(self, _buf):
            raise socket.timeout("UDP 161 timeout")

        def close(self):
            pass

    monkeypatch.setattr(socket, "socket", lambda *_a, **_kw: _TimeoutUDPSock())
    dead_rep = SNMPClient(target_ip="192.0.2.2", community="public", simulate=False).query_switch()
    assert dead_rep.reachable is False
    assert dead_rep.error_message != ""


def test_arp_conflict_and_duplicate_ip_detection(monkeypatch):
    # 1. Raw RFC 5227 ARP Probe frame construction (42 bytes Ethernet + ARP)
    frame = ARPConflictDetector.build_arp_request(
        src_mac=b"\xb8\x27\xeb\x11\x22\x33",
        sender_ip="0.0.0.0",
        target_ip="192.0.2.10",
    )
    assert len(frame) == 42
    assert frame[12:14] == b"\x08\x06"

    # 2. Real conflict analysis (simulate=False) when another MAC claims local IP and gateway has dual MACs
    det = ARPConflictDetector(interface="eth0", listen_sec=0.05, simulate=False)
    monkeypatch.setattr(NetworkDetector, "get_ip_address_cidr", lambda _i=None: "192.0.2.10/24")
    monkeypatch.setattr(NetworkDetector, "get_mac_address", lambda _i=None: "dc:a6:32:00:00:01")
    monkeypatch.setattr(NetworkDetector, "get_default_gateway", lambda: {"gateway": "192.0.2.1"})
    monkeypatch.setattr("shutil.which", lambda _b: None)

    def _inject_conflicting_macs(local_ip, local_mac, gw_ip, ip_to_macs):
        ip_to_macs.setdefault("192.0.2.10", set()).update({"dc:a6:32:00:00:01", "b0:be:76:aa:bb:cc"})
        ip_to_macs.setdefault("192.0.2.1", set()).update({"00:1e:bd:00:00:01", "c4:ad:34:99:88:77"})
        return True, 2, 1

    monkeypatch.setattr(det, "_raw_arp_probe_and_listen", _inject_conflicting_macs)
    rep = det.run_scan()
    assert isinstance(rep, ARPConflictReport)
    assert rep.has_conflict is True
    assert len(rep.conflicts) >= 2


def test_v040_dialogs_and_advanced_discovery_view():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QThreadPool
    from PySide6.QtWidgets import QApplication
    from cirak.gui.dialogs.snmp_switch_dialog import SwitchSNMPDialog
    from cirak.gui.dialogs.wifi_connect_dialog import WiFiConnectDialog
    from cirak.gui.views.rogue_dhcp_view import RogueDHCPView

    app = QApplication.instance() or QApplication([])
    assert app is not None

    wifi_dlg = WiFiConnectDialog(initial_ssid="eduroam", initial_security="WPA2-Enterprise (802.1X)")
    assert wifi_dlg.auth_mode == "eap"
    assert wifi_dlg.eap_method == "ttls"
    assert wifi_dlg.phase2_auth == "pap"

    snmp_dlg = SwitchSNMPDialog(initial_ip="192.0.2.2", initial_community="public", auto_query=False)
    sim_report = SNMPClient(target_ip="192.0.2.2", community="public", simulate=True).query_switch()
    snmp_dlg._on_query_finished(sim_report)
    assert snmp_dlg.table.rowCount() == sim_report.total_ports
    snmp_dlg._set_port_filter("ADMIN-DOWN")
    assert snmp_dlg.table.rowCount() == sim_report.admin_down_ports

    adv_view = RogueDHCPView()
    assert adv_view.rogue_card is not None
    assert adv_view.arp_card is not None
    assert adv_view.snmp_card is not None
    wifi_dlg.close()
    snmp_dlg.close()
    adv_view.close()
    QThreadPool.globalInstance().waitForDone(3000)
    app.processEvents()
