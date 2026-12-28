"""``ApplianceNat``, the released name of ``testprotocols.nat_rules:NatRules``."""

from __future__ import annotations

from testprotocols.nat_rules import NatRules

__all__ = ["ApplianceNat", "NatRules"]

ApplianceNat = NatRules
"""Deprecated: use NatRules. Removal not before the first release 6 months after the release
that deprecates it."""
