"""USP agent — the gateway's User Services Platform agent (the ``usp`` tier).

The agent connects to a controller over a message transport and exposes the
device's data model to it. This capability is the agent's controller
configuration and its own endpoint identifier. TR-069 is the other management
protocol and stays on ``tr069_client``.

In scope: the agent's controllers (write, remove, read), the agent's own
endpoint identifier.

Out of scope: the CWMP client (see ``tr069_client``), the controller itself
(a test-bed role), the data model the agent exposes.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.cpe_gateway import UspAgentState, UspController


@runtime_checkable
class UspAgent(Protocol):
    """Abstract contract for the gateway's USP agent."""

    def set_controller(self, controller: UspController) -> None:
        """Add *controller*, or change the held one with its ``endpoint_id``; paired read
        ``list_controllers``. Every other controller stays as held.

        A new controller takes the device's own default for each setting the record has no field
        for; where the family requires such a setting and documents no default, the add is refused
        per value, naming it. A change keeps those settings as held. Where the family can make the
        change only by removing the controller and adding it again, and holds a credential that no
        read returns, the change is refused per value: ``remove_controller`` first is the way out. A
        family that holds one controller refuses another ``endpoint_id`` per value while one is
        held, naming the held one, with the same way out. Where the device holds two controllers
        with this ``endpoint_id``, the write is refused per value, naming them, with the same way
        out.

        ``UspController.path`` is the WebSocket resource path and ``None`` on the other
        transports. A family that configures the agent through its own files writes them and
        restarts the agent: the two steps are named.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found controller list where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...

    def remove_controller(self, endpoint_id: str) -> None:
        """Remove the controller *endpoint_id*; paired read ``list_controllers``.

        Raises ``KeyError`` if the agent holds none. The removal takes the controller whole,
        settings no read reports included, and every held entry with that ``endpoint_id``. A
        credential or an access right goes with it: ``set_controller`` brings back what
        ``UspController`` states and nothing more. The last controller is removed like any other:
        the list is then empty.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found controller list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def list_controllers(self) -> list[UspController]:
        """Return every controller the agent holds, one switched off with ``enabled=False``; the
        empty list where it holds none. Two held entries with one ``endpoint_id`` are both reported.
        A controller the family keeps outside its configured controllers, for a service of its own,
        is left out; the driver's docstring names it.
        """
        ...

    def get_agent_state(self) -> UspAgentState:
        """Return the agent's own endpoint identifier."""
        ...
