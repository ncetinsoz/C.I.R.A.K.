"""
OPSEC compliance, RFC 5737 / RFC 2606 synthetic defaults, runtime settings.json overrides,
and package version synchronization tests.
"""

import ipaddress
import json
from pathlib import Path
import tomllib
from cirak import __version__, config


RFC5737_NETS = (
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
)
RFC2606_DOMAINS = ("example.com", "example.net", "example.org", "example.edu")


def _is_rfc5737_ip(ip_str: str) -> bool:
    addr = ipaddress.ip_address(ip_str)
    return any(addr in net for net in RFC5737_NETS)


def _is_rfc2606_host_or_url(val: str) -> bool:
    host = val.split("://")[-1].split("/")[0].split(":")[0].lower()
    return any(host == dom or host.endswith("." + dom) for dom in RFC2606_DOMAINS)


def test_config_synthetic_rfc5737_and_rfc2606_defaults():
    """Ensure all network defaults in cirak/config.py strictly use RFC 5737 and RFC 2606."""
    assert ipaddress.ip_network(config.DEFAULT_SUBNET_CIDR) == ipaddress.ip_network("192.0.2.0/24")
    assert ipaddress.ip_network(config.SECONDARY_SUBNET_CIDR) == ipaddress.ip_network("198.51.100.0/24")

    assert _is_rfc5737_ip(config.DEFAULT_STATIC_IP)
    assert _is_rfc5737_ip(config.DEFAULT_GATEWAY)
    assert _is_rfc5737_ip(config.DEFAULT_DNS_SERVER)
    assert len(config.APPROVED_DHCP_SERVERS) >= 2
    assert all(_is_rfc5737_ip(srv) for srv in config.APPROVED_DHCP_SERVERS)

    assert config.FALLBACK_DNS_TARGET == "example.edu"
    assert config.DEFAULT_NTP_SERVER == "ntp.example.org"
    assert _is_rfc2606_host_or_url(config.DEFAULT_DNS_TARGET)
    assert _is_rfc2606_host_or_url(config.FALLBACK_DNS_TARGET)
    assert _is_rfc2606_host_or_url(config.DEFAULT_EXTERNAL_URL)
    assert _is_rfc2606_host_or_url(config.INTERNAL_CAMPUS_URL)
    assert _is_rfc2606_host_or_url(config.DEFAULT_NTP_SERVER)


def test_config_load_user_settings_override_and_corrupt_fallback(tmp_path: Path):
    """Verify field overrides are loaded from settings.json and corrupt JSON falls back safely."""
    missing = config.load_user_settings(tmp_path / "nonexistent.json")
    assert missing["ntp_server"] == "ntp.example.org"
    assert missing["approved_dhcp_servers"] == config.APPROVED_DHCP_SERVERS

    custom_file = tmp_path / "settings.json"
    custom_file.write_text(
        json.dumps(
            {
                "ntp_server": "time.example.edu",
                "internal_campus_url": "https://portal.example.edu",
                "approved_dhcp_servers": ["203.0.113.10", "203.0.113.11"],
                "subnet_prefix": "invalid_type_ignored",
            }
        ),
        encoding="utf-8",
    )
    loaded = config.load_user_settings(custom_file)
    assert loaded["ntp_server"] == "time.example.edu"
    assert loaded["internal_campus_url"] == "https://portal.example.edu"
    assert loaded["approved_dhcp_servers"] == ["203.0.113.10", "203.0.113.11"]
    assert loaded["subnet_prefix"] == 24

    corrupt_file = tmp_path / "corrupt_settings.json"
    corrupt_file.write_text("{broken json", encoding="utf-8")
    fallback = config.load_user_settings(corrupt_file)
    assert fallback["ntp_server"] == "ntp.example.org"


def test_pyproject_version_matches_package_version():
    pyproject_path = config.BASE_DIR / "pyproject.toml"
    parsed = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    assert parsed["project"]["version"] == "0.4.1"
    assert __version__ == "0.4.1"
    assert parsed["project"]["version"] == __version__
