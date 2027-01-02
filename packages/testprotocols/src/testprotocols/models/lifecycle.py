"""Device-lifecycle data models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SoftwareImage:
    """A software image held on the device.

    *image_id* is the device's identifier for the image, as ``stage_image`` returns it; *version*
    the software version it carries. *running* marks the image the device runs now, *next_boot* the
    one it boots next — the state ``activate_image``, ``rollback_image`` and ``commit_image``
    change.

    *next_boot* is the image a restart gives now. Between an activation and its commit that is the
    committed image, while *running* is the activated one.
    """

    image_id: str
    version: str
    running: bool = False
    next_boot: bool = False
