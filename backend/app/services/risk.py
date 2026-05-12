"""Placeholder interfaces for external risk checks.

In MVP all checkers are stubs. They expose a stable interface that future
integrations (ORSR, trademark APIs, registrar APIs) can implement without
changing call sites.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class RiskFinding:
    level: str          # low | medium | high | unknown
    note: str           # human-readable note


class CommercialRegisterChecker(Protocol):
    def check(self, company_name: str) -> RiskFinding: ...


class TrademarkChecker(Protocol):
    def check(self, company_name: str) -> RiskFinding: ...


class DomainAvailabilityChecker(Protocol):
    def check(self, domain: str) -> RiskFinding: ...


class StubCommercialRegisterChecker:
    """MVP stub. Always returns 'unknown — needs manual verification'."""

    def check(self, company_name: str) -> RiskFinding:
        return RiskFinding(level="unknown", note="needs manual verification (ORSR not wired in MVP)")


class StubTrademarkChecker:
    def check(self, company_name: str) -> RiskFinding:
        return RiskFinding(level="unknown", note="needs manual verification (trademark API not wired in MVP)")


class StubDomainAvailabilityChecker:
    def check(self, domain: str) -> RiskFinding:
        return RiskFinding(level="unknown", note="domain availability not verified in MVP")


def default_checkers() -> tuple[CommercialRegisterChecker, TrademarkChecker, DomainAvailabilityChecker]:
    return StubCommercialRegisterChecker(), StubTrademarkChecker(), StubDomainAvailabilityChecker()
