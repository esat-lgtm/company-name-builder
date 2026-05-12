"""Domain-provisioner interface and a Cloudflare placeholder.

The provisioner is the single integration seam for everything domain-related
that needs to *change state* (rather than just check it):

- create a DNS zone after a package is sold
- add A / CNAME / MX records for the new owner
- mark a domain as transferred

In MVP we ship only the stub. The Cloudflare implementation is a clearly
labelled placeholder so the call sites are stable and the future ticket is
obvious.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Protocol


logger = logging.getLogger(__name__)


@dataclass
class ProvisionResult:
    ok: bool
    detail: str
    provider_ref: str | None = None


class DomainProvisioner(Protocol):
    name: str

    def ensure_zone(self, domain: str) -> ProvisionResult: ...
    def upsert_record(self, domain: str, *, type: str, name: str, content: str, proxied: bool = False) -> ProvisionResult: ...


class StubDomainProvisioner:
    name = "stub"

    def ensure_zone(self, domain: str) -> ProvisionResult:
        logger.info("stub provisioner: ensure_zone %s (no-op in MVP)", domain)
        return ProvisionResult(ok=False, detail="Domain provisioner not wired in MVP", provider_ref=None)

    def upsert_record(self, domain: str, *, type: str, name: str, content: str, proxied: bool = False) -> ProvisionResult:
        logger.info("stub provisioner: upsert_record %s %s %s -> %s (no-op)", domain, type, name, content)
        return ProvisionResult(ok=False, detail="Domain provisioner not wired in MVP", provider_ref=None)


class CloudflareDomainProvisioner:
    """Placeholder for a Cloudflare-backed implementation.

    Concrete implementation is part of the post-MVP roadmap. The class is here
    so that `app.services.providers.get_domain_provisioner()` has a real type
    to instantiate as soon as the integration is built.
    """

    name = "cloudflare"

    def __init__(self, *, api_token: str, account_id: str = "") -> None:
        self._api_token = api_token
        self._account_id = account_id

    def ensure_zone(self, domain: str) -> ProvisionResult:
        raise NotImplementedError("Cloudflare integration is not implemented yet")

    def upsert_record(self, domain: str, *, type: str, name: str, content: str, proxied: bool = False) -> ProvisionResult:
        raise NotImplementedError("Cloudflare integration is not implemented yet")
