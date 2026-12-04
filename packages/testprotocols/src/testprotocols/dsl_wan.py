"""xDSL WAN template — the state of an xDSL line, read only.

In scope: whether the line is synchronised, its trained standard, rates and noise margins. Out
of scope: every xDSL write.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import DslLineState


@runtime_checkable
class DslWan(Protocol):
    """Abstract contract for the read of a router's xDSL lines.

    Composed by the ``DslRouterDevice`` tier.
    """

    def get_dsl_state(self, line: str) -> DslLineState:
        """Return the state of the xDSL line *line*.

        *line* is the family's own name for the line (an interface on most families, a
        controller on one). Raises ``KeyError`` if no such line exists.

        ``mode`` is an open value. Every optional field is ``None`` where the family does not
        print it, and the rates are ``None`` unless the line is up.

        No write.
        """
        ...
