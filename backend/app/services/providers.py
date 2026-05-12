"""Central registry of swappable provider integrations.

Every external system the platform may integrate with — AI content, domain
provisioning, ORSR, trademark — is fetched through a `get_*()` factory here.
The factory reads `settings` to decide which implementation to return.

Rules:
- Default to a safe stub (no network, deterministic output).
- A real implementation must be importable from this module and must
  implement the matching Protocol.
- Never call an external service in module-import code. Defer to method calls
  so that misconfiguration only fails when the feature is actually used.
"""
from __future__ import annotations

import logging

from app.core.config import settings
from app.services.ai_generator import (
    AIBrandGenerator,
    MockAIBrandGenerator,
)
from app.services.domain_provisioner import (
    CloudflareDomainProvisioner,
    DomainProvisioner,
    StubDomainProvisioner,
)
from app.services.risk import (
    CommercialRegisterChecker,
    DomainAvailabilityChecker,
    StubCommercialRegisterChecker,
    StubDomainAvailabilityChecker,
    StubTrademarkChecker,
    TrademarkChecker,
)


logger = logging.getLogger(__name__)


def get_ai_generator() -> AIBrandGenerator:
    provider = (settings.AI_PROVIDER or "mock").lower()
    if provider in {"mock", "", "stub"}:
        return MockAIBrandGenerator()
    # Real providers (Anthropic / OpenAI / …) get wired here once implemented.
    # For now we fall through with a warning so a misconfigured deployment
    # still produces something instead of crashing.
    logger.warning("AI_PROVIDER=%r has no real implementation yet — using mock.", provider)
    return MockAIBrandGenerator()


def get_domain_provisioner() -> DomainProvisioner:
    provider = (settings.DOMAIN_PROVIDER or "stub").lower()
    if provider == "cloudflare":
        if not settings.CLOUDFLARE_API_TOKEN:
            logger.warning("DOMAIN_PROVIDER=cloudflare but CLOUDFLARE_API_TOKEN is unset — using stub.")
            return StubDomainProvisioner()
        return CloudflareDomainProvisioner(
            api_token=settings.CLOUDFLARE_API_TOKEN,
            account_id=settings.CLOUDFLARE_ACCOUNT_ID,
        )
    return StubDomainProvisioner()


def get_commercial_register_checker() -> CommercialRegisterChecker:
    if (settings.ORSR_PROVIDER or "stub").lower() != "stub":
        logger.warning("ORSR_PROVIDER=%r has no real implementation yet — using stub.", settings.ORSR_PROVIDER)
    return StubCommercialRegisterChecker()


def get_trademark_checker() -> TrademarkChecker:
    if (settings.TRADEMARK_PROVIDER or "stub").lower() != "stub":
        logger.warning("TRADEMARK_PROVIDER=%r has no real implementation yet — using stub.", settings.TRADEMARK_PROVIDER)
    return StubTrademarkChecker()


def get_domain_availability_checker() -> DomainAvailabilityChecker:
    # Falls back to the stub. When Cloudflare integration lands, this can
    # return a Cloudflare-backed checker.
    return StubDomainAvailabilityChecker()
