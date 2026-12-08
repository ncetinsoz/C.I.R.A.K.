"""
Tests for SettingsManager: RFC 5737/2606 defaults, strict input validation, 0600 file permissions,
password-stripping safety, and error paths.
"""

import json
from pathlib import Path
import socket
import stat
from cirak.backend.settings_manager import SettingsManager


def test_settings_validation_and_persistence(tmp_path: Path):
    cfg_file = tmp_path / "settings.json"
    mgr = SettingsManager(settings_path=cfg_file, simulate=True)

    # Default NTP server must use RFC 2606 reserved domain (.example / .example.org)
    assert mgr.settings.ntp_server.endswith((".example", ".example.org", ".example.edu"))

    # Strict IPv4 validations (reject multicast, loopback, unspecified, command injection)
    assert mgr.validate_ipv4("192.0.2.10") is True
    assert mgr.validate_ipv4("198.51.100.53") is True
    assert mgr.validate_ipv4("127.0.0.1") is False
    assert mgr.validate_ipv4("224.0.0.1") is False
    assert mgr.validate_ipv4("0.0.0.0") is False
    assert mgr.validate_ipv4("999.1.1.1") is False
    assert mgr.validate_ipv4("192.0.2.10; rm -rf /") is False

    assert mgr.validate_prefix(24) is True
    assert mgr.validate_prefix(7) is False
    assert mgr.validate_prefix(31) is False

    assert mgr.validate_vlan(100) is True
    assert mgr.validate_vlan(0) is False
    assert mgr.validate_vlan(4095) is False

    # Unicast (RFC 7042) vs Multicast / all-zero MAC validation
    assert mgr.validate_mac("00:00:5e:00:53:01") is True
    assert mgr.validate_mac("01:00:0c:cc:cc:cc") is False
    assert mgr.validate_mac("00:00:00:00:00:00") is False

    assert mgr.validate_hostname("ntp.example.org") is True
    assert mgr.validate_hostname("ntp.example.org && whoami") is False

    # Apply static IP + VLAN in simulation mode and verify 0600 permissions
    mgr.settings.ip_mode = "static"
    mgr.settings.static_ip = "192.0.2.10"
    mgr.settings.subnet_prefix = 24
    mgr.settings.gateway = "192.0.2.1"
    mgr.settings.dns_server = "198.51.100.53"
    mgr.settings.vlan_enabled = True
    mgr.settings.vlan_id = 100
    ok, _msg = mgr.apply_network_config("eth0")
    assert ok is True
    assert cfg_file.exists()
    assert stat.S_IMODE(cfg_file.stat().st_mode) == 0o600

    # Ensure plaintext password/psk fields injected into settings.json are ignored on load
    raw_data = json.loads(cfg_file.read_text(encoding="utf-8"))
    raw_data["wifi_password"] = "should_not_load"
    cfg_file.write_text(json.dumps(raw_data), encoding="utf-8")

    reloaded = SettingsManager(settings_path=cfg_file, simulate=True)
    assert reloaded.settings.static_ip == "192.0.2.10"
    assert reloaded.settings.gateway == "192.0.2.1"
    assert reloaded.settings.vlan_id == 100
    assert not hasattr(reloaded.settings, "wifi_password")

    ok_ntp, msg_ntp = mgr.sync_ntp_time("ntp.example.org")
    assert ok_ntp is True
    assert "ntp.example.org" in msg_ntp


def test_settings_real_failure_paths_and_injection_rejection(tmp_path: Path, monkeypatch):
    """Verify simulate=False rejects invalid interface names and reports real kernel/NTP failures."""
    cfg_file = tmp_path / "settings.json"
    mgr = SettingsManager(settings_path=cfg_file, simulate=False)

    ok_bad_iface, _ = mgr.apply_network_config("eth0;id")
    assert ok_bad_iface is False

    mgr.settings.ip_mode = "static"
    mgr.settings.static_ip = "192.0.2.10"
    mgr.settings.subnet_prefix = 24
    mgr.settings.gateway = "192.0.2.1"
    mgr.settings.dns_server = "198.51.100.53"
    mgr.settings.vlan_enabled = False
    mgr.settings.custom_mac_enabled = False
    monkeypatch.setattr(mgr, "_run_privileged", lambda _cmd: False)

    ok_apply, msg_apply = mgr.apply_network_config("eth0")
    assert ok_apply is False
    assert "atanamadı" in msg_apply

    class _TimeoutSock:
        def settimeout(self, _t):
            pass

        def sendto(self, *_args):
            raise socket.timeout("timed out")

        def close(self):
            pass

    monkeypatch.setattr(socket, "socket", lambda *_args, **_kwargs: _TimeoutSock())
    ok_ntp, _msg_ntp = mgr.sync_ntp_time("ntp.example.org")
    assert ok_ntp is False


def test_system_info_and_tactile_settings_widgets():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from cirak.gui.views.settings_view import SystemInfoDialog, SettingsView

    app = QApplication.instance() or QApplication([])
    assert app is not None

    specs = SystemInfoDialog.collect_system_specs()
    assert "0.4.1" in specs["sw_version"]
    assert specs["hw_model"] != ""
    assert specs["ram_info"] != ""
    assert specs["disk_info"] != ""
    assert specs["os_kernel"] != ""

    view = SettingsView()
    assert view.chk_vlan.isCheckable() is True
    view.chk_vlan.setChecked(True)
    assert view.chk_vlan.isChecked() is True
    assert "AKTİF" in view.chk_vlan.text()

    view.chk_mac.setChecked(True)
    assert view.chk_mac.isChecked() is True
    assert "AKTİF" in view.chk_mac.text()
    view.clock_timer.stop()
    view.close()
