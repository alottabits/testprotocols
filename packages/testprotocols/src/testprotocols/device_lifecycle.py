"""Device lifecycle template.

Defines the abstract contract for controlling a managed device through its boot lifecycle — boot
detection, factory reset, reboot and finalization — and through its software and configuration
lifecycle: the firmware upgrade in one action, the staged image members (list, stage, remove,
activate, roll back, commit) a family with more than one image slot publishes, and the export and
import of its configuration archive. Each lever promises the device's acknowledgement; its effect is
confirmed by ``wait_for_boot`` and the reads named per member.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.device_management import ImageSource
from testprotocols.models.lifecycle import SoftwareImage


@runtime_checkable
class DeviceLifecycle(Protocol):
    """Abstract contract for device lifecycle and boot management operations.

    No member undoes: a failure raises and the driver puts nothing back. The device-wide
    operations — ``reset``, ``factory_reset``, ``upgrade_firmware`` and
    ``import_configuration`` — act on the whole device: a failure raises (``factory_reset``
    may report it as ``False``) and the device keeps what it took; ``reset`` is confirmed by
    the matching ``wait_for_boot``. Restoring a device is the caller's: export the
    configuration first and import it back.

    A family that upgrades in one action (``upgrade_firmware``) and publishes no staged images
    raises ``NotSupportedError`` from all five staged members: ``list_images``, ``stage_image``,
    ``activate_image``, ``rollback_image`` and ``commit_image``.

    Files a call places on the device (a staged image, a configuration file) and leaves
    after a failure are not partial state: the state a failure outcome names is what the
    device runs and what it will run at its next start.
    """

    def verify_booting(self) -> None:
        """Verify that the device has entered the boot process since the most recent restart a
        member of this protocol caused."""
        ...

    @deprecated(
        "Deprecated: use verify_booting. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def verify_cpe_is_booting(self) -> None:
        """Verify that the device has entered the boot process.

        Deprecated: use verify_booting. Removal not before the first release 6 months after
        the release that deprecates it.
        """
        ...

    def wait_for_boot(self, timeout_s: int | None = None) -> None:
        """Block until the device has completed booting.

        Implementations verify completion via a signal that unambiguously postdates the most recent
        restart a member of this protocol caused — for example, comparing an ACS-side
        ``last_boot_time`` against a timestamp captured before the reset was issued. Raises
        ``TimeoutError`` if completion is not observed within *timeout_s*; when *timeout_s* is
        ``None`` the implementation applies its own default deadline.

        A restart no member caused, such as the device's own return to the committed image, has no
        baseline: a test recognises it by ``DeviceInfo.software_version`` and the uptime.
        """
        ...

    def factory_reset(self, method: str | None = None) -> bool:
        """Perform a factory reset via the given method. Return True on success.

        The reset erases the configuration; software images stay (other stored data, such as
        logs or keys, may also be erased, per family). It never erases the images and never
        keeps any of the startup or running configuration; boot settings outside them (image
        locations, a boot options file) may stay. *method* is the channel the reset goes
        through, in the implementer's own words (``None``: its default channel).

        The member records the baseline that ``wait_for_boot`` and ``verify_booting`` compare with,
        as ``reset`` does.

        The way back is ``import_configuration`` of an archive ``export_configuration`` returned
        before; what that archive does not hold (keys, logs, other stored data, per family) is
        not restored.
        """
        ...

    def reset(self, method: str | None = None) -> None:
        """Perform a reset (soft or hard) using the given method.

        The implementation is expected to capture an internal baseline
        (e.g. a wall-clock timestamp) so the matching ``wait_for_boot()``
        call can confirm the device's post-reset boot is fresh, not a
        stale signal from before the reset was issued.

        On a family that boots from a saved configuration, what was written and not saved is lost;
        the driver never saves as part of a reset.
        """
        ...

    def finalize_boot(self) -> bool:
        """Finalize the boot sequence and return True if the device is ready."""
        ...

    def upgrade_firmware(self, image: ImageSource) -> None:
        """Upgrade the device's firmware from *image*.

        A lever: the acknowledgement is the family accepting the transfer and the apply; confirmed
        by ``wait_for_boot`` and then ``DeviceInfo.software_version``. On a family that uploads the
        image and then reboots, the two steps are named and a rejection raises naming the step; the
        driver puts nothing back. On a family that publishes the staged members it is
        ``stage_image``, ``activate_image`` and ``reset`` in that order, each step named the same
        way. On a family whose only activation restarts the device it is ``stage_image`` and
        ``activate_image`` with *restart*. The member never commits. Call ``wait_for_boot``; where
        ``list_images`` then shows that the running image is not ``next_boot``, call
        ``commit_image``. A ``checksum_sha256`` on *image* is treated as ``stage_image`` treats it.

        The member records the baseline that ``wait_for_boot`` and ``verify_booting`` compare with,
        as ``reset`` does.

        The way back, on a family that publishes the staged members, is ``activate_image`` with the
        previously running image, then ``reset``; on a family whose only activation restarts the
        device, it is ``rollback_image`` with *restart*, or ``activate_image`` with *restart*, and
        ``commit_image`` where ``list_images`` shows the same. On a family that keeps no previous
        image, it is staging the previous version again (an image the driver staged earlier stays
        listed and can be activated again by its id). On a family that holds its images in banks,
        the previous image is in the other bank until the next staging.
        """
        ...

    def list_images(self) -> list[SoftwareImage]:
        """Return the software images held on the device; raises ``NotSupportedError`` where the
        family publishes no image list (a family that upgrades in one action, ``upgrade_firmware``).
        The same holds for ``stage_image``, ``activate_image``, ``rollback_image`` and
        ``commit_image``.

        The read that shows the image writes' effect: after ``stage_image`` the returned id is
        listed; after ``activate_image`` that image is ``next_boot``; after one with *restart* it is
        ``running``, and where the family asks for a commit it is ``next_boot`` only after
        ``commit_image``; after ``rollback_image`` the previously running image is ``next_boot``
        again. With no activation pending, what a rollback does is per family, as each archetype
        design composing ``DeviceLifecycle`` records for its families (§8 Driver-facing neutrality
        notes): it raises, re-selects the running image, or makes the other held image
        ``next_boot``.
        """
        ...

    def stage_image(self, image: ImageSource) -> str:
        """Transfer the software *image* onto the device.

        Returns the device's identifier for the staged image. Staging does not
        change the running software. Where *image* carries a ``checksum_sha256`` the
        transfer is verified against it and a mismatch raises naming the step; ``None``
        skips the check. A family that publishes no SHA-256 check of a stored image refuses
        a given checksum per value (``NotSupportedError``) before any I/O.
        """
        ...

    def remove_image(self, image_id: str) -> None:
        """Delete the staged image *image_id* from the device's storage; it is then absent from
        ``list_images``.

        Raises ``KeyError`` where no image of that id is held. The image the device runs and
        the image set to boot next are refused per value (``NotSupportedError``, naming the
        image), on every family and before any write: the contract never removes either,
        whatever the device would allow. A family that holds its images in banks, where staging
        replaces the image of the other bank, refuses the member (``NotSupportedError``); its
        docstring states that staging replaces the other bank's image and that getting that
        image back needs the caller's own copy of it. A family whose cited pages show no
        removal form refuses the member.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found staged images where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def activate_image(self, image_id: str, *, restart: bool = False) -> None:
        """Make the staged image *image_id* the one the device boots next.

        ``KeyError`` if *image_id* is not staged.

        *restart* ``False``: the image takes effect at the next reset, and the device keeps running.
        ``True``: the activation restarts the device at once, and the member records the baseline
        that ``wait_for_boot`` and ``verify_booting`` compare with, as ``reset`` does. A family that
        has one form only refuses the other per value, naming the one it has. On a family that takes
        an activated image back unless it is committed, the docstring names the time the family
        gives; this member never commits (``commit_image``).

        On a family that saves the running configuration to the startup configuration when it
        sets the boot image, the member also saves every pending configuration change; the
        driver states it in a ``lossy:`` line.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found next-boot image where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def rollback_image(self, *, restart: bool = False) -> None:
        """Make the previously running image the one the device boots next.

        With no activation pending, what a rollback does is per family, as each archetype
        design composing ``DeviceLifecycle`` records for its families (§8 Driver-facing
        neutrality notes): it raises, re-selects the running image, or makes the other held
        image ``next_boot``.

        *restart* as in ``activate_image``. Before the commit of an activated image it ends that
        activation; after it, it returns to the image that ran before. Where a family says that the
        device may restart, *restart* ``True`` is the value to give, and the member records the
        baseline only where the device's answer announces the restart. A test calls
        ``wait_for_boot``, which waits for the new start where the baseline was recorded, and then
        sees by the uptime (``DeviceHealth.get_seconds_uptime``) whether the device restarted.

        On a family that saves the running configuration to the startup configuration when it
        sets the boot image, the member also saves every pending configuration change; the
        driver states it in a ``lossy:`` line.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found next-boot image where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def commit_image(self) -> None:
        """Keep the activated image the device runs: without this, a family that asks for a commit
        goes back to the image it ran before, after a time or at the next restart. Confirmed by
        ``list_images``: the running image is then ``next_boot``. With nothing to commit, nothing is
        sent. A family that keeps an activated image without a commit raises ``NotSupportedError``.
        ``finalize_boot`` does not commit.
        """
        ...

    def export_configuration(self) -> bytes:
        """Return the device's configuration archive in the family's own format, opaque to
        the contract; the paired write is ``import_configuration``.

        Where the family's configuration is text, the archive is that text encoded. A test
        round-trips it (export, change, import, compare); it never interprets the content.
        """
        ...

    def import_configuration(self, archive: bytes, replace: bool = True) -> None:
        """Apply the configuration *archive* ``export_configuration`` returned.

        With *replace* the device's configuration becomes *archive*; without it, *archive*
        is merged into the configuration the device holds. A family whose import only
        replaces refuses ``replace=False`` per value (``NotSupportedError``) before any
        I/O.

        A lever. The call returns once the device has acknowledged every step: on a family
        that restarts to take the configuration, it returns at the acknowledgement of the
        activation step, as ``reset`` does, with the baseline the matching ``wait_for_boot``
        compares against captured; the configuration is held once that ``wait_for_boot``,
        which is the caller's, returns. The driver does not read the configuration back. The
        effect is confirmed by the test re-reading a setting it changed after the export, or
        by exporting again.

        After an import of a text configuration, :meth:`export_configuration` holds
        *archive*, not *archive* alone: every line of it in its context, the children of a
        line in the order written only where the device evaluates them in order, and the
        lines the device generates itself besides.

        A failure before the activation step raises naming the step and puts nothing back;
        a failure at or after it raises and the device keeps what it took. The activation
        step is the first step that changes what the device runs or will run at its next
        start. A caller that needs the as-found configuration back exports it before the
        call and imports it again (``replace=True``) after a failure.
        """
        ...
