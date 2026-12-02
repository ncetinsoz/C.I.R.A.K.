"""
Tests for Layer 7 External & Internal HTTP reachability and failure handling.
"""

import urllib.error
import urllib.request
from cirak.backend.external_test import ExternalTest
from cirak.core.models import TestStatus


def test_external_simulation():
    test = ExternalTest(target_url="http://example.org", internal_url="http://example.edu", simulate=True)
    res = test.run()

    assert res.status == TestStatus.PASSED
    assert res.details["http_status"] == 200
    assert res.details["latency_ms"] > 0
    assert res.details["is_online"] is True


def test_external_real_http_failure_and_partial_warning(monkeypatch):
    """Verify simulate=False returns FAILED when all HTTP probes fail and WARNING on partial LAN/WAN reachability."""
    def _always_fail(_req, timeout=2.5):
        raise urllib.error.URLError("Network is unreachable")

    monkeypatch.setattr(urllib.request, "urlopen", _always_fail)
    test_offline = ExternalTest(target_url="http://example.org", internal_url="http://example.edu", simulate=False)
    res_offline = test_offline.run()
    assert res_offline.status == TestStatus.FAILED
    assert res_offline.details["external_ok"] is False
    assert res_offline.details["internal_ok"] is False

    call_count = {"n": 0}

    class _FakeHTTPResp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def getcode(self):
            return 200

    def _first_ok_second_fail(_req, timeout=2.5):
        call_count["n"] += 1
        if call_count["n"] == 1:
            return _FakeHTTPResp()
        raise urllib.error.URLError("Internal portal unreachable")

    monkeypatch.setattr(urllib.request, "urlopen", _first_ok_second_fail)
    test_partial = ExternalTest(target_url="http://example.org", internal_url="http://example.edu", simulate=False)
    res_partial = test_partial.run()
    assert res_partial.status == TestStatus.WARNING
