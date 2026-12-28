"""``ApplianceUplinks``, the released name of ``testprotocols.wan_uplinks:WanUplinks``."""

from __future__ import annotations

from testprotocols.wan_uplinks import WanUplinks

__all__ = ["ApplianceUplinks", "WanUplinks"]

ApplianceUplinks = WanUplinks
"""Deprecated: use WanUplinks. Removal not before the first release 6 months after the release
that deprecates it."""
