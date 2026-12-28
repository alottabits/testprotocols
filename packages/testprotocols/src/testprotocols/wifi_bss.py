"""WiFi / WifiBss template.

Defines the abstract contract for per-SSID / per-VAP configuration on a
WiFi-capable device: lifecycle, security, MAC ACL authorization,
broadcast suppression, VLAN binding, max-clients, DTIM, and captive-portal
admin.

A BSS is identified by a stable logical *name* the test supplies at
creation time (matching the AaaClient.add_server pattern). The SSID
broadcast string can change later via set_ssid without affecting the
identity of the BSS in the contract.

802.1X / Enterprise security references RADIUS servers by *name* — the
referenced server must be registered via the AaaClient template
composed on the same device. Drivers whose device does not compose
AaaClient cannot satisfy EAP modes — they raise on those
*security_mode* values.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.wifi import (
    MfpMode,
    WifiAcl,
    WifiAclMode,
    WifiBand,
    WifiBssConfig,
    WifiSecurityMode,
)


@runtime_checkable
class WifiBss(Protocol):
    """Abstract contract for per-SSID / per-VAP WiFi configuration."""

    # --- Lifecycle ---

    def create_bss(
        self,
        name: str,
        band: WifiBand | str,
        ssid: str,
        security_mode: WifiSecurityMode | str,
        *,
        passphrase: str | None = None,
        radius_server_name: str | None = None,
        mfp: MfpMode | str = "optional",
        vlan_id: int | None = None,
        max_clients: int | None = None,
        broadcast_enabled: bool = True,
        dtim_period: int = 2,
    ) -> None:
        """Create a new BSS on *band*, identified by *name*.

        *band* is a :class:`~testprotocols.models.wifi.WifiBand`. *security_mode* is
        a :class:`~testprotocols.models.wifi.WifiSecurityMode`: ``OPEN``, ``OWE``,
        ``WPA2_PSK``, ``WPA2_EAP``, ``WPA3_SAE``, ``WPA3_EAP``, ``WPA3_EAP_192``,
        ``WPA2_WPA3_PSK_MIXED`` or ``WPA2_WPA3_EAP_MIXED`` (the released strings
        ``"Open"``, ``"WPA2-PSK"`` and so on). *mfp* is a
        :class:`~testprotocols.models.wifi.MfpMode`: ``OFF``, ``OPTIONAL`` or
        ``REQUIRED`` (``"off"``, ``"optional"``, ``"required"``).

        Any string that names no member raises ``ValueError`` before any device I/O.

        Deprecated: the plain ``str`` forms of *band*, *security_mode* and *mfp*; the
        parameters narrow to :class:`~testprotocols.models.wifi.WifiBand`,
        :class:`~testprotocols.models.wifi.WifiSecurityMode` and
        :class:`~testprotocols.models.wifi.MfpMode`. Removal not before the first release 6
        months after the release that deprecates it.

        Required arguments per security_mode:
        - PSK / SAE / mixed-PSK modes: *passphrase* required
        - EAP / mixed-EAP modes: *radius_server_name* required, must
          reference a server registered via AaaClient on this device
        - Open / OWE: neither required

        A *passphrase* given with a PSK, SAE or mixed-PSK mode is 8 to 63 printable ASCII
        characters (IEEE 802.11); with ``WPA2_PSK`` alone it may instead be exactly 64
        hexadecimal digits, the raw key. Any other text is a caller error in every family
        (``ValueError`` before any device I/O): it is never sent, truncated or padded. The
        error names the parameter. With any other mode
        *passphrase* is not used and not checked.

        Management-frame protection is required by some security modes (IEEE 802.11 and
        the WPA3 specification): ``WPA3_SAE``, ``WPA3_EAP`` and ``WPA3_EAP_192`` (the
        WPA3-only modes), ``OWE``, and any security mode on a BSS on 6 GHz. For these a
        driver applies ``REQUIRED`` whatever *mfp* says, and the paired read
        (``get_bss_config``) reports ``REQUIRED``, or ``None`` where the device does not report
        the setting.

        Raises ValueError on a duplicate *name* or on missing
        mode-required arguments.
        """
        ...

    def delete_bss(self, name: str) -> None:
        """Delete the BSS identified by *name*. Raises KeyError if absent."""
        ...

    def list_bss(self) -> list[WifiBssConfig]:
        """Return all BSS configurations on the device (without secrets)."""
        ...

    def get_bss_config(self, name: str) -> WifiBssConfig:
        """Return the full configuration of the BSS identified by *name* (without secret).

        Raises KeyError if absent.
        """
        ...

    # --- Admin state ---

    def set_enabled(self, name: str, enabled: bool) -> None:
        """Enable or disable the BSS without deleting it.

        The radio stays up (DFS continues, neighbour scanning continues);
        only the BSS stops broadcasting and accepting clients.
        """
        ...

    def set_access_point_enabled(self, name: str, enabled: bool) -> None:
        """Switch the access point that serves the network name *name* on or off, keeping the
        BSS's other settings and its own switch (``set_enabled``).

        Paired read: ``get_bss_config(name).access_point_enabled``. Raises ``KeyError`` if no BSS
        with that name exists. A family with one switch per BSS refuses ``False`` per value
        (``NotSupportedError``) before anything is sent; ``True`` there sends nothing.
        """
        ...

    # --- SSID broadcast ---

    def set_ssid(self, name: str, ssid: str) -> None:
        """Change the broadcast SSID string of the BSS identified by *name*.

        Does not change the logical *name* (which remains the contract handle).
        """
        ...

    def set_broadcast_enabled(self, name: str, enabled: bool) -> None:
        """Suppress or restore SSID broadcast in beacons (hidden SSID)."""
        ...

    # --- Security ---

    def set_security(
        self,
        name: str,
        mode: WifiSecurityMode | str,
        *,
        passphrase: str | None = None,
        radius_server_name: str | None = None,
        mfp: MfpMode | str = "optional",
    ) -> None:
        """Reconfigure the security of an existing BSS.

        Same value space (``WifiSecurityMode``, ``MfpMode``), required-argument
        rules and *passphrase* format as ``create_bss``. As there, ``WPA3_SAE``,
        ``WPA3_EAP``, ``WPA3_EAP_192``, ``OWE`` and any BSS on 6 GHz require
        management-frame protection: a driver applies
        ``REQUIRED`` whatever *mfp* says, and the paired read (``get_bss_config``)
        reports ``REQUIRED``, or ``None`` where the device does not report the setting.
        Reconfiguration disconnects currently associated clients on most
        drivers; tests should expect re-association.
        """
        ...

    # --- MAC ACL — per-BSS authorization scheme ---

    def set_acl_mode(self, name: str, mode: WifiAclMode | str) -> None:
        """Set the per-BSS MAC ACL mode.

        *mode* is a :class:`~testprotocols.models.wifi.WifiAclMode`:
        - ``DISABLED`` (``"disabled"``) — no MAC filtering; the BSS's ACL list is ignored
        - ``ALLOW`` (``"allow"``) — allow-list (whitelist); only MACs in the ACL may associate
        - ``DENY`` (``"deny"``) — deny-list (blacklist); MACs in the ACL are blocked

        Any string that names no member raises ``ValueError``.

        Deprecated: the plain ``str`` form of *mode*; the parameter narrows to
        :class:`~testprotocols.models.wifi.WifiAclMode`. Removal not before the first release 6
        months after the release that deprecates it.

        Raises KeyError if *name* is not registered.
        """
        ...

    def add_acl_entry(self, name: str, mac: str) -> None:
        """Add *mac* to the BSS's ACL list. No-op if already present.

        Effective filtering depends on the current ACL mode.
        Raises KeyError if *name* is not registered.
        """
        ...

    def remove_acl_entry(self, name: str, mac: str) -> None:
        """Remove *mac* from the BSS's ACL list. No-op if absent.

        Raises KeyError if *name* is not registered.
        """
        ...

    def clear_acl(self, name: str) -> None:
        """Remove all entries from the BSS's ACL list. Mode is unchanged.

        Raises KeyError if *name* is not registered.
        """
        ...

    def get_acl(self, name: str) -> WifiAcl:
        """Return the BSS's MAC ACL state (mode + entries).

        Raises KeyError if *name* is not registered.
        """
        ...

    # --- VLAN binding ---

    def set_vlan(self, name: str, vlan_id: int | None) -> None:
        """Bind the BSS to *vlan_id*, or pass None to remove the binding (untagged)."""
        ...

    # --- Capacity / timing ---

    def set_max_clients(self, name: str, max_clients: int | None) -> None:
        """Cap concurrent associations at *max_clients*, or pass None to remove the cap."""
        ...

    def set_dtim_period(self, name: str, period: int) -> None:
        """Set the DTIM period (number of beacons between DTIM transmissions). Typical: 1-5."""
        ...

    # --- Captive portal (minimal on-AP surface) ---

    def set_captive_portal(
        self,
        name: str,
        enabled: bool,
        redirect_url: str | None = None,
    ) -> None:
        """Enable or disable the per-BSS captive portal.

        When enabled, *redirect_url* is the splash page clients are
        redirected to. Voucher / local-account / splash-HTML upload are
        out of scope here — they belong to WifiController.
        """
        ...
