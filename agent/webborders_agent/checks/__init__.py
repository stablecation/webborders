"""Monitoring check registry. Checks run in order and the chain stops at the first failure.

To add a check, subclass Check, give it a unique `name` and include it in DEFAULT_CHAIN
(server-side schema support is required before a new phase can be submitted).
"""
from webborders_agent.checks.base import Check, ProbeContext
from webborders_agent.checks.dns_check import DNSCheck
from webborders_agent.checks.http_check import HTTPCheck
from webborders_agent.checks.tcp_check import TCPCheck
from webborders_agent.checks.tls_check import TLSCheck

DEFAULT_CHAIN = [DNSCheck(), TCPCheck(), TLSCheck(), HTTPCheck()]

__all__ = ["Check", "ProbeContext", "DEFAULT_CHAIN", "DNSCheck", "TCPCheck", "TLSCheck", "HTTPCheck"]
