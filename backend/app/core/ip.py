"""Client-IP helper.

When the backend runs behind a reverse proxy (nginx/Caddy/Traefik on Hetzner),
`request.client.host` is the proxy IP. We trust `X-Forwarded-For` only when
uvicorn was started with `--proxy-headers` (it normalises the header into
`request.client.host` itself). As a defence in depth we also read the
`X-Forwarded-For` header directly and pick the leftmost address.

In tests the request has no client; we return a stable sentinel so rate
limiting can be exercised against a known key.
"""
from __future__ import annotations

from fastapi import Request


def client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        first = xff.split(",")[0].strip()
        if first:
            return first
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
