"""A released consumer that names the old classes keeps type-checking: each old name is the
new class itself, so annotations, device attributes and returns all still match."""

from testprotocols import ApplianceNat, ApplianceUplinks, RadiusClient
from testprotocols.aaa_client import AaaClient
from testprotocols.devices.sdwan import SdwanApplianceDevice
from testprotocols.models import AaaServerConfig, RadiusServerConfig


class ReleasedDevice:
    """A released device's attributes, declared with the old names."""

    appliance_nat: ApplianceNat
    uplinks: ApplianceUplinks


def released_reads(device: SdwanApplianceDevice, radius: RadiusClient) -> list[RadiusServerConfig]:
    nat: ApplianceNat = device.appliance_nat
    uplinks: ApplianceUplinks = device.uplinks
    client: AaaClient = radius
    configs: list[AaaServerConfig] = radius.list_servers()
    del nat, uplinks, client
    return configs
