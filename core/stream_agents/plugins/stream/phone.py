import logging
from dataclasses import dataclass, field
from typing import Optional

from stream_agents.core import phone as core_phone

from ._backend import Backend
from ._generated.api.default import (
    attach_phone_number,
    buy_phone_number,
    detach_phone_number,
    list_phone_numbers,
    place_phone_call,
    press_phone_digits,
    release_phone_number,
    search_phone_numbers,
    transfer_phone_call,
)
from ._generated.models import (
    AttachedNumber,
    AttachNumberRequest,
    BuyNumberRequest,
    ErrorResponse,
    NumberSearchResult,
    PhoneCapability,
    PhoneNumber,
    PhoneNumberType,
    PlaceCallRequest,
    PlaceCallRequestCustom,
    PlaceCallRequestHeaders,
    PressDigitsRequest,
    TransferCallRequest,
)
from ._generated.models import PlacedCall as GeneratedPlacedCall
from ._generated.types import UNSET, Unset

logger = logging.getLogger(__name__)


class BaseCall:
    """Base class for inbound and outbound calls on the Stream router.

    Subclasses provide the `session_id` and `_backend` fields, which the requests use.
    """

    session_id: str
    _backend: Backend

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
                must be a number that the customer owns, as listed by `Phone.numbers()`.
                The person at the new number sees it as the caller ID.
            to: The phone number to transfer the call to, in E.164 format.

        Returns:
            The second call, from `from_` to `to`.

        Raises:
            RuntimeError: If the router rejects the transfer. The message contains the
                reason that the router gives. If the router reports that the phone
                provider did not confirm the transfer, the person can still get the
                call, so don't transfer again at once. Also raised if the call has no
                session.
        """
        if not self.session_id:
            raise RuntimeError(
                "the call has no session to transfer into; attach the number again "
                "to get a session for its calls"
            )
        response = await transfer_phone_call.asyncio(
            client=self._backend.client(),
            body=TransferCallRequest(from_=from_, to=to, session_id=self.session_id),
        )
        if isinstance(response, ErrorResponse):
            raise RuntimeError(response.error.message)
        if response is None:
            raise RuntimeError("the router did not answer with a call")

        logger.info("transferring to %s, vendor call %s", to, response.vendor_call_id)
        phone_call = OutboundCall.from_response(
            response, self._backend, from_=from_, to=to
        )
        # The router answers a transfer without the session, but the second call is
        # routed into the Stream call of this session.
        phone_call.session_id = self.session_id
        return phone_call


@dataclass(kw_only=True)
class OutboundCall(BaseCall, core_phone.OutboundCall):
    """An outbound phone call made through the Stream router."""

    _backend: Backend = field(repr=False, compare=False)

    @classmethod
    def from_response(
        cls, response: GeneratedPlacedCall, backend: Backend, *, from_: str, to: str
    ) -> "OutboundCall":
        """Create an `OutboundCall` from the router response to a call or transfer request.

        The response doesn't contain the phone numbers, so the caller passes them.
        """
        return cls(
            vendor_call_id=response.vendor_call_id,
            status=response.status,
            vendor=_or_empty(response.vendor),
            session_id=_or_empty(response.session_id),
            from_=from_,
            to=to,
            _backend=backend,
        )

    async def press_digits(self, digits: str) -> None:
        """Press keys on the call, for example to get through a phone menu.

        The router finds the call by its phone provider, `vendor`. The call to the new
        number in a transfer has an empty `vendor`, because the router doesn't report
        the phone provider of that call. For that call, `press_digits` raises
        `RuntimeError`, because the router can't find the call.

        Args:
            digits: The keys to press: 0-9, A-D, * and #. "w" is a short pause and
                "W" is a long pause, for example "ww1#".

        Raises:
            RuntimeError: If the router rejects the request. The message contains the
                reason that the router gives, for example that the phone provider of
                the call can't press keys.
        """
        # No `is None` check: a successful request is a 204 with no body, which parses to None.
        response = await press_phone_digits.asyncio(
            vendor_call_id=self.vendor_call_id,
            client=self._backend.client(),
            body=PressDigitsRequest(digits=digits, vendor=self.vendor),
        )
        if isinstance(response, ErrorResponse):
            raise RuntimeError(response.error.message)

        # The digits are not logged, because they can be a PIN.
        logger.info("pressed digits on phone call %s", self.vendor_call_id)


@dataclass(kw_only=True)
class InboundCall(BaseCall, core_phone.InboundCall):
    """An incoming phone call on the Stream router."""

    _backend: Backend = field(repr=False, compare=False)


CallContext = InboundCall


class PhoneCalls(core_phone.PhoneCallsAPI):
    """Creates outbound phone calls through the Stream router."""

    def __init__(self, backend: Backend):
        self._backend = backend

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
        detect_voicemail: bool = False,
    ) -> OutboundCall:
        """Create an outbound phone call.

        The router asks the phone provider to dial `to` from `from_`. When the person
        answers, the phone provider routes the audio into the `agent` call of the
        session, ``agent:<session id>``. The method returns when the phone provider
        accepts the call, which happens before the phone starts to ring. The agent must
        join the Stream call before the person answers, otherwise it doesn't hear them.
        `Agent.outbound_call` creates the call and joins it in the correct order.

        Args:
            from_: The phone number to call from, in E.164 format. It must be a number
                that the customer owns, as listed by `Phone.numbers()`. The person sees
                it as the caller ID.
            to: The phone number to call, in E.164 format.
            session_id: The session that owns the call. If empty, the router chooses one.
            ring_timeout: How long the phone rings before the call stops, in seconds. If
                None, the phone provider's default applies, which is long enough to
                reach voicemail.
            initial_digits: DTMF digits to send after the person answers, for example
                "ww1234#" to reach an extension behind a phone menu.
            headers: Custom SIP headers to send with the call. Not every phone provider
                supports them, and a provider that doesn't rejects the call instead of
                dropping the headers.
            custom: Custom key-value data to attach to the call. The agent in the call
                can read it.
            detect_voicemail: If True, the phone provider detects when the call reaches
                voicemail, and the agent then performs the specified action.
                `Agent.outbound_call(voicemail=...)` sets this option and the action
                together. A phone provider that can't detect machines ignores this
                option and doesn't reject the call.

        Returns:
            The outbound call.

        Raises:
            RuntimeError: If the router rejects the call. The message contains the reason
                that the router gives. A phone provider that doesn't support
                `ring_timeout`, `initial_digits` or `headers` rejects the call instead of
                ignoring the option.
        """
        request = PlaceCallRequest(from_=from_, to=to)
        if session_id:
            request.session_id = session_id
        if ring_timeout is not None:
            request.ring_timeout_seconds = int(ring_timeout)
        if initial_digits:
            request.initial_digits = initial_digits
        if headers:
            request_headers = PlaceCallRequestHeaders()
            request_headers.additional_properties = dict(headers)
            request.headers = request_headers
        if custom:
            request_custom = PlaceCallRequestCustom()
            request_custom.additional_properties = dict(custom)
            request.custom = request_custom
        if detect_voicemail:
            request.detect_voicemail = True

        response = await place_phone_call.asyncio(
            client=self._backend.client(), body=request
        )
        if isinstance(response, ErrorResponse):
            raise RuntimeError(response.error.message)
        if response is None:
            raise RuntimeError("the router did not answer with a call")

        logger.info("calling %s, vendor call %s", to, response.vendor_call_id)
        return OutboundCall.from_response(response, self._backend, from_=from_, to=to)


class Phone:
    """The phone API of the acceleration backend: outbound calls and phone numbers.

    `calls` creates outbound calls. The other methods list, search, buy, attach, detach
    and release your phone numbers.

    Stream SIP accepts only inbound calls. To make an outbound call, the phone provider
    dials the person and routes the audio into a Stream call. The agent must be in that
    call to be heard, and `Agent.outbound_call` joins it for you.

    Example:
        ```python
        agent = Agent(
            edge=getstream.Edge(),
            agent_user=agent_user,
            llm=stream.Accelerated(config="john"),
            phone=stream.Phone(),
        )
        async with agent.outbound_call(from_=held, to=person):
            await agent.finish()
        ```
    """

    def __init__(
        self,
        url: Optional[str] = None,
        customer_id: Optional[str] = None,
        backend: Optional[Backend] = None,
    ):
        """Create a client for the phone API of a router.

        Args:
            url: The base URL of the router. Defaults to the `STREAM_ACCELERATION_URL`
                environment variable.
            customer_id: The customer that the calls are billed to. Defaults to the
                `STREAM_ACCELERATION_CUSTOMER_ID` environment variable.
            backend: An existing backend to share, for example `Client.backend`. When
                it is set, `url` and `customer_id` are ignored.
        """
        self.backend = backend or Backend(url=url, customer_id=customer_id)
        self.calls = PhoneCalls(self.backend)

    async def numbers(self) -> list[PhoneNumber]:
        """List the phone numbers that this customer owns, which outbound calls use as `from_`."""
        held = await list_phone_numbers.asyncio(client=self.backend.client())
        if isinstance(held, ErrorResponse):
            raise RuntimeError(held.error.message)
        if held is None:
            raise RuntimeError("the router did not answer with any numbers")
        return held

    async def search(
        self,
        country: str,
        vendor: Optional[str] = None,
        area_code: Optional[str] = None,
        contains: Optional[str] = None,
        prefix: Optional[str] = None,
        locality: Optional[str] = None,
        administrative_area: Optional[str] = None,
        number_type: Optional[PhoneNumberType] = None,
        features: Optional[list[PhoneCapability]] = None,
        limit: int = 10,
    ) -> NumberSearchResult:
        """Search for numbers to buy, at one vendor or all of them.

        Naming a vendor searches only that one. Leaving it out asks every vendor that has
        credentials, and merges what they offer cheapest first. A vendor whose API cannot
        express one of the filters is reported in `skipped` rather than asked without it.

        Args:
            country: The country to search in.
            vendor: Search only this vendor. Defaults to every vendor with credentials.
            area_code: Restrict to this area code.
            contains: Restrict to numbers containing this substring.
            prefix: Restrict to numbers starting with this prefix.
            locality: Restrict to this locality.
            administrative_area: Restrict to this administrative area.
            number_type: What kind of number to search for.
            features: Capabilities the number must have.
            limit: Maximum numbers to return.

        Returns:
            The numbers offered, cheapest first, and which vendors were skipped and why.

        Raises:
            RuntimeError: If the router refused the search, saying why.
        """
        result = await search_phone_numbers.asyncio(
            client=self.backend.client(),
            country=country,
            vendor=vendor if vendor is not None else UNSET,
            area_code=area_code if area_code is not None else UNSET,
            contains=contains if contains is not None else UNSET,
            prefix=prefix if prefix is not None else UNSET,
            locality=locality if locality is not None else UNSET,
            administrative_area=administrative_area
            if administrative_area is not None
            else UNSET,
            number_type=number_type if number_type is not None else UNSET,
            features=features if features is not None else UNSET,
            limit=limit,
        )
        if isinstance(result, ErrorResponse):
            raise RuntimeError(result.error.message)
        if result is None:
            raise RuntimeError("the router did not answer with a search result")
        return result

    async def buy(
        self,
        vendor: str,
        e164: str,
        country: Optional[str] = None,
    ) -> PhoneNumber:
        """Buy a number, which starts its monthly charge.

        Args:
            vendor: Who to buy the number from.
            e164: The number to buy.
            country: The country the number was offered from. Most vendors buy by number
                alone; the few that buy out of a country's inventory need this.

        Returns:
            The bought number.

        Raises:
            RuntimeError: If the router refused the purchase, saying why.
        """
        request = BuyNumberRequest(vendor=vendor, e164=e164)
        if country is not None:
            request.country = country

        bought = await buy_phone_number.asyncio(
            client=self.backend.client(), body=request
        )
        if isinstance(bought, ErrorResponse):
            raise RuntimeError(bought.error.message)
        if bought is None:
            raise RuntimeError("the router did not answer with a bought number")

        logger.info("bought %s from %s", bought.e164, vendor)
        return bought

    async def attach(
        self,
        e164: str,
        allowed_ips: Optional[list[str]] = None,
    ) -> AttachedNumber:
        """Point a number at the agent.

        Creates the SIP inbound trunk and routing rule and tells the vendor to send calls
        there. This is what turns a bought number into one that reaches an agent. Every
        caller lands in a call of their own, ``agent:<session id>``, handed to a worker as
        an `InboundCall` naming the session to open.

        Args:
            e164: The number to attach.
            allowed_ips: The vendor's signalling addresses, as IPs or CIDR blocks.

        Returns:
            Where the trunk and routing rule were created, and the SIP URI the vendor sends
            calls to.

        Raises:
            RuntimeError: If the router refused to attach the number, saying why.
        """
        body: AttachNumberRequest | Unset = UNSET
        if allowed_ips is not None:
            body = AttachNumberRequest(allowed_ips=allowed_ips)

        attached = await attach_phone_number.asyncio(
            e164=e164, client=self.backend.client(), body=body
        )
        if isinstance(attached, ErrorResponse):
            raise RuntimeError(attached.error.message)
        if attached is None:
            raise RuntimeError("the router did not answer with an attached number")

        logger.info("attached %s, sip_uri %s", e164, attached.sip_uri)
        return attached

    async def detach(self, e164: str) -> None:
        """Stop a number from receiving calls, but keep it.

        The number is still charged, and outbound calls can still be made from it. Call
        `attach` to receive calls on it again.

        Args:
            e164: The number to detach.

        Raises:
            RuntimeError: If the router refused to detach the number, saying why.
        """
        # No `is None` check: a successful detach is a 204 with no body, which parses to None.
        detached = await detach_phone_number.asyncio(
            e164=e164, client=self.backend.client()
        )
        if isinstance(detached, ErrorResponse):
            raise RuntimeError(detached.error.message)

        logger.info("detached %s", e164)

    async def release(self, e164: str) -> None:
        """Give a number back, which stops its monthly charge.

        Args:
            e164: The number to release.

        Raises:
            RuntimeError: If the router refused to release the number, saying why.
        """
        # No `is None` check: a successful release is a 204 with no body, which parses
        # to None, so treating that as a failure would fail every release that worked.
        released = await release_phone_number.asyncio(
            e164=e164, client=self.backend.client()
        )
        if isinstance(released, ErrorResponse):
            raise RuntimeError(released.error.message)

        logger.info("released %s", e164)


def _or_empty(value: object) -> str:
    """Read an optional string the router may have left out."""
    if value is UNSET or value is None:
        return ""
    return str(value)
