import pytest

from webborders_agent.safety import UnsafeTarget, is_public_ip, parse_target_url


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "172.16.0.1", "169.254.169.254",
                                "100.64.0.1", "0.0.0.0", "::1", "fe80::1", "fc00::1", "::ffff:127.0.0.1", "224.0.0.1", "not-an-ip"])
def test_non_public_addresses_are_rejected(ip):
    assert not is_public_ip(ip)


@pytest.mark.parametrize("ip", ["1.1.1.1", "8.8.8.8", "208.80.154.224", "2606:4700:4700::1111"])
def test_public_addresses_are_accepted(ip):
    assert is_public_ip(ip)


@pytest.mark.parametrize("url", [
    "http://example.org/", "https://127.0.0.1/", "https://[::1]/", "https://localhost/",
    "https://printer.local/", "https://user:pass@example.org/", "https://example.org:8443/", "ftp://example.org/",
    "https://intranet/", "https://metadata.internal/",
])
def test_unsafe_targets_are_refused(url):
    with pytest.raises(UnsafeTarget):
        parse_target_url(url)


def test_safe_target_is_parsed():
    assert parse_target_url("https://www.wikipedia.org/wiki?x=1") == ("www.wikipedia.org", 443, "/wiki?x=1")
    assert parse_target_url("https://www.wikipedia.org") == ("www.wikipedia.org", 443, "/")
