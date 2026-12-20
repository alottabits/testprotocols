"""The refusal a ``testoperations`` operation raises itself, and the test of a driver's.

``testprotocols`` defines no refusal class (``GAPS.md``, 2026-12-02): a driver raises its own,
or its framework's, under the name ``NotSupportedError``. An operation therefore recognises a
driver's refusal by that name along the exception's classes, and raises its own under the same
name.
"""

from __future__ import annotations


class NotSupportedError(Exception):
    """A refusal raised by an operation: the request names something the device does not hold."""


def is_refusal(error: BaseException) -> bool:
    """Whether *error* is a ``NotSupportedError`` of any driver or framework."""
    return any(cls.__name__ == "NotSupportedError" for cls in type(error).__mro__)
