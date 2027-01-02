"""DeviceLifecycle.factory_reset keeps its released signature (*method*, the channel) and
states what it erases; a released call type-checks and runs unchanged."""

from __future__ import annotations

import inspect

from testprotocols import models
from testprotocols.device_lifecycle import DeviceLifecycle
from testprotocols.models import ImageSource, SoftwareImage


class _Lifecycle:
    """A driver written against the contract; it records what it is asked."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None]] = []

    def verify_booting(self) -> None: ...

    def verify_cpe_is_booting(self) -> None: ...

    def wait_for_boot(self, timeout_s: int | None = None) -> None: ...

    def factory_reset(self, method: str | None = None) -> bool:
        self.calls.append(("factory_reset", method))
        return True

    def reset(self, method: str | None = None) -> None:
        self.calls.append(("reset", method))

    def finalize_boot(self) -> bool:
        return True

    def upgrade_firmware(self, image: ImageSource) -> None: ...

    def list_images(self) -> list[SoftwareImage]:
        return []

    def stage_image(self, image: ImageSource) -> str:
        return "image"

    def activate_image(self, image_id: str, *, restart: bool = False) -> None: ...

    def rollback_image(self, *, restart: bool = False) -> None: ...

    def commit_image(self) -> None: ...

    def remove_image(self, image_id: str) -> None: ...

    def export_configuration(self) -> bytes:
        return b""

    def import_configuration(self, archive: bytes, replace: bool = True) -> None: ...


def _released_caller(lifecycle: DeviceLifecycle) -> None:
    lifecycle.factory_reset(method="sw")
    lifecycle.factory_reset("sw")
    lifecycle.factory_reset()
    lifecycle.reset(method="sw")


def test_a_released_call_type_checks_and_runs() -> None:
    lifecycle = _Lifecycle()
    _released_caller(lifecycle)
    assert lifecycle.calls == [
        ("factory_reset", "sw"),
        ("factory_reset", "sw"),
        ("factory_reset", None),
        ("reset", "sw"),
    ]


def test_factory_reset_keeps_its_released_signature_and_states_what_it_erases() -> None:
    signature = inspect.signature(DeviceLifecycle.factory_reset)
    assert list(signature.parameters) == ["self", "method"]
    assert signature.parameters["method"].annotation == "str | None"
    doc = " ".join((DeviceLifecycle.factory_reset.__doc__ or "").split())
    assert "erases the configuration" in doc and "software images stay" in doc
    assert not hasattr(models, "FactoryResetScope") and not hasattr(models, "ResetMethod")
