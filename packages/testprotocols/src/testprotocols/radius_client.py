"""``RadiusClient``, the released name of ``testprotocols.aaa_client:AaaClient``."""

from __future__ import annotations

from testprotocols.aaa_client import AaaClient

__all__ = ["AaaClient", "RadiusClient"]

RadiusClient = AaaClient
"""Deprecated: use AaaClient. Removal not before the first release 6 months after the release
that deprecates it."""
