"""
Tests for Subnet ARP Scanner, L2 arp-scan output parsing, vendor OUI lookup, and error handling.
"""

import ipaddress
import subprocess
from cirak.backend.arp_scanner import ARPScanner


def test_arp_scanner_simulation():
    found_callbacks = []
    scanner = ARPScanner(simulate=True)
    devices = scanner.scan_subnet(subnet_prefix="192.0.2.", on_host_found=found_callbacks.append)

    assert len(devices) >= 5
    assert len(found_callbacks) == len(devices)
    for dev in devices:
        ipaddress.IPv4Address(dev.ip)
        assert len(dev.mac.split(":")) == 6
        assert dev.vendor != ""


def test_arp_scanner_parses_arp_scan_output(monkeypatch):
    synthetic_stdout = (
        "Interface: eth0, type: EN10MB, MAC: dc:a6:32:00:00:01, IPv4: 192.0.2.10\n"
        "192.0.2.1\t00:1e:bd:11:22:33\tEnterprise Gateway\n"
        "192.0.2.45\tb8:27:eb:44:55:66\tRaspberry Pi Device\n"
        "2 packets received by filter, 0 packets dropped by kernel\n"
    )

    monkeypatch.setattr("shutil.which", lambda binary: "/usr/sbin/arp-scan" if binary == "arp-scan" else None)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args[0], 0, stdout=synthetic_stdout, stderr=""),
    )

    discovered = []
    scanner = ARPScanner(interface="eth0", simulate=False)
    devices = scanner.scan_subnet(subnet_prefix="192.0.2.", on_host_found=discovered.append)

    assert len(devices) == 2
    assert len(discovered) == 2
    assert devices[0].ip == "192.0.2.1"
    assert devices[0].mac == "00:1e:bd:11:22:33"
    assert devices[0].vendor == "Enterprise Gateway"
    assert devices[1].ip == "192.0.2.45"
    assert "Raspberry Pi" in scanner._guess_vendor("b8:27:eb:44:55:66")
    assert scanner._guess_vendor("02:aa:bb:cc:dd:ee") == "Genel Ağ Cihazı"


def test_arp_scanner_returns_empty_on_unreachable_subnet(monkeypatch):
    """Ensure simulate=False never fabricates hosts when arp-scan and ping fail."""
    monkeypatch.setattr("shutil.which", lambda _binary: None)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args[0], 1, stdout="", stderr=""),
    )

    scanner = ARPScanner(interface="eth0", simulate=False)
    devices = scanner.scan_subnet(subnet_prefix="192.0.2.", start_host=1, end_host=3, max_workers=2)
    assert devices == []
