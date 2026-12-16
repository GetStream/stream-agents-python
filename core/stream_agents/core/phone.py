"""Abstract phone call classes that `Agent` uses to make, answer and transfer calls.

The implementations live in plugins, such as the bundled `stream` plugin, because the
phone API belongs to the acceleration backend and not to the core. `Agent` depends only
on these classes, so the core does not import any plugin.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Protocol


@dataclass
class OutboundCall(ABC):
    """An outbound phone call from a phone number that the customer owns.

    The phone provider dials the number and routes the audio into a Stream call. The
    agent must already be in that Stream call when the person answers, otherwise it
    doesn't hear them.

    Attributes:
        vendor_call_id: The ID of the call at the phone provider.
        status: The call status that the phone provider reports, for example "queued".
        from_: The phone number that the call is made from. The person sees it as the
            caller ID.
        to: The number being called.
        vendor: The name of the phone provider that makes the call.
        session_id: The ID of the session that owns the call.
    """

    vendor_call_id: str
    status: str
    from_: str
    to: str
    vendor: str = ""
    session_id: str = ""

    @property
    def call_id(self) -> str:
        """The ID of the Stream call that receives the audio of this phone call.

        The router routes every outbound call into the `agent` call of its session, so
        this ID is the session ID.
        """
        return self.session_id

    @property
    def call_type(self) -> str:
        """The type of the Stream call that receives the audio, or empty without a session."""
        return "agent" if self.session_id else ""

    @abstractmethod
    async def transfer(self, *, from_: str, to: str) -> "OutboundCall":
        """Transfer an active phone call to another number.

        Transfer creates a second call under the hood. The phone provider dials the
        new number, and when the person answers, the router routes the call into the
        same Stream call. The method returns when the phone provider accepts the call,
        before the new number rings. After the person joins, the agent can leave the
        call. The person on the call is never moved. If the new number doesn't answer,
        the original call continues.

        Args:
            from_: The phone number to call the new number from, in E.164 format. It
                must be a number that the customer owns. The person at the new number
                sees it as the caller ID.
            to: The phone number to transfer the call to, in E.164 format.

        Returns:
            The second call, from `from_` to `to`.
        """


@dataclass
class InboundCall(ABC):
    """An inbound phone call to a phone number that the customer owns.

    The caller reaches the Stream call over SIP before the router reports the call, so
    the Stream call already exists. The agent joins this call and doesn't create a new
    one.

    Attributes:
        call_id: The ID of the Stream call that the caller is in. The agent must join
            this call to hear the caller.
        call_type: The type of the Stream call that the caller is in.
        session_id: The session that the router opens for the call. The Stream call is
            the `agent` call of this session, ``agent:<session id>``. It is empty when
            the number was attached before the router opened sessions for calls. Attach
            the number again to get a session.
        called_number: The number that the caller dialed. An agent that serves several
            numbers uses it to know which line the call came in on.
        caller_number: The phone number of the caller. It is empty when the caller had
            not finished joining when the router reported the call, so an empty value
            doesn't mean that the caller left.
        custom: Custom key-value data attached to the call.
        at: The time the call arrived. Compare it with the current time to know how long
            the call waited before it reached the agent.
    """

    call_id: str
    call_type: str = "agent"
    session_id: str = ""
    called_number: str = ""
    caller_number: str = ""
    custom: dict[str, str] = field(default_factory=dict)
    at: Optional[datetime] = None

    @abstractmethod
    async def transfer(self, *, from_: str, to: str) -> OutboundCall:
        """Transfer an active phone call to another number.

        Transfer creates a second call under the hood. The phone provider dials the
        new number, and when the person answers, the router routes the call into the
        same Stream call. The method returns when the phone provider accepts the call,
        before the new number rings. After the person joins, the agent can leave the
        call. The person on the call is never moved. If the new number doesn't answer,
        the original call continues.

        Args:
            from_: The phone number to call the new number from, in E.164 format. It
                must be a number that the customer owns. The person at the new number
                sees it as the caller ID.
            to: The phone number to transfer the call to, in E.164 format.

        Returns:
            The second call, from `from_` to `to`.
        """


CallContext = InboundCall


class PhoneCallsAPI(ABC):
    """Creates outbound phone calls through a phone provider."""

    @abstractmethod
    async def create(
        self,
        *,
        from_: str,
        to: str,
        session_id: str = "",
        ring_timeout: Optional[float] = None,
        initial_digits: str = "",
        headers: Optional[dict[str, str]] = None,
        custom: Optional[dict[str, str]] = None,
    ) -> OutboundCall:
        """Create an outbound phone call.

        The phone provider dials `to` from `from_` and routes the audio into the `agent`
        call of the session. The method returns when the phone provider accepts the
        call, which happens before the phone starts to ring.
        """


class Phone(Protocol):
    """A phone provider that the agent uses to make outbound calls."""

    @property
    def calls(self) -> PhoneCallsAPI: ...
