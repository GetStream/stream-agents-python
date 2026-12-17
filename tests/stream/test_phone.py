import json
from typing import Any, AsyncIterator, Optional

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from stream_agents.plugins import stream


class Router:
    """A stand-in for the acceleration router that stores the body of each phone request.

    It is a real server rather than a stub object, so what the plugin sends is what a
    router would receive.
    """

    def __init__(self):
        self.call_request: Optional[dict[str, Any]] = None
        self.transferred: Optional[dict[str, Any]] = None
        self.searched: Optional[dict[str, Any]] = None
        self.bought: Optional[dict[str, Any]] = None
        self.attached: Optional[dict[str, Any]] = None
        self.attached_e164: Optional[str] = None
        self.released_e164: Optional[str] = None
        self.detached_e164: Optional[str] = None
        self.pressed: Optional[dict[str, Any]] = None
        self.pressed_call_id: Optional[str] = None
        self.url = ""
        self.refuse = ""

    def app(self) -> web.Application:
        app = web.Application()
        app.router.add_post("/v1/phone/calls", self._place)
        app.router.add_post("/v1/phone/calls/transfer", self._transfer)
        app.router.add_post("/v1/phone/calls/{vendor_call_id}/digits", self._press)
        app.router.add_get("/v1/phone/numbers/available", self._search)
        app.router.add_post("/v1/phone/numbers", self._buy)
        app.router.add_post("/v1/phone/numbers/{e164}/attach", self._attach)
        app.router.add_delete("/v1/phone/numbers/{e164}/attach", self._detach)
        app.router.add_delete("/v1/phone/numbers/{e164}", self._release)
        return app

    async def _place(self, request: web.Request) -> web.Response:
        self.call_request = await request.json()
        if self.refuse:
            return web.json_response(
                status=400,
                data={
                    "error": {
                        "message": self.refuse,
                        "type": "invalid_request",
                        "code": "invalid_request",
                        "doc_url": "https://getstream.io/agents/docs/api/errors/#invalid_request",
                    }
                },
            )
        return web.json_response(
            status=202,
            data={
                "vendor_call_id": "CA123",
                "status": "queued",
                "vendor": "twilio",
                "session_id": self.call_request.get("session_id", "session-made-up"),
            },
        )

    async def _transfer(self, request: web.Request) -> web.Response:
        self.transferred = await request.json()
        if self.refuse:
            return web.json_response(
                status=400,
                data={
                    "error": {
                        "message": self.refuse,
                        "type": "invalid_request",
                        "code": "invalid_request",
                        "doc_url": "https://getstream.io/agents/docs/api/errors/#invalid_request",
                    }
                },
            )
        return web.json_response(
            status=202,
            data={"vendor_call_id": "CA456", "status": "queued"},
        )

    async def _press(self, request: web.Request) -> web.Response:
        self.pressed_call_id = request.match_info["vendor_call_id"]
        self.pressed = await request.json()
        if self.refuse:
            return web.json_response(
                status=400,
                data={
                    "error": {
                        "message": self.refuse,
                        "type": "invalid_request",
                        "code": "invalid_request",
                        "doc_url": "https://getstream.io/agents/docs/api/errors/#invalid_request",
                    }
                },
            )
        return web.Response(status=204)

    async def _search(self, request: web.Request) -> web.Response:
        self.searched = dict(request.query)
        if self.refuse:
            return web.json_response(
                status=400,
                data={
                    "error": {
                        "message": self.refuse,
                        "type": "invalid_request",
                        "code": "invalid_request",
                        "doc_url": "https://getstream.io/agents/docs/api/errors/#invalid_request",
                    }
                },
            )
        return web.json_response(
            status=200,
            data={
                "numbers": [
                    {
                        "e164": "+15125551234",
                        "vendor": "telnyx",
                        "country": "US",
                        "capabilities": ["voice", "sms"],
                    }
                ],
                "skipped": [
                    {"vendor": "twilio", "reason": "cannot search by area_code"}
                ],
            },
        )

    async def _buy(self, request: web.Request) -> web.Response:
        self.bought = await request.json()
        if self.refuse:
            return web.json_response(
                status=400,
                data={
                    "error": {
                        "message": self.refuse,
                        "type": "invalid_request",
                        "code": "invalid_request",
                        "doc_url": "https://getstream.io/agents/docs/api/errors/#invalid_request",
                    }
                },
            )
        return web.json_response(
            status=201,
            data={
                "e164": self.bought["e164"],
                "vendor": self.bought["vendor"],
                "country": self.bought.get("country", "US"),
                "capabilities": ["voice"],
                "monthly_cost_micros": 1_000_000,
                "purchased_at": "2026-01-01T00:00:00Z",
            },
        )

    async def _attach(self, request: web.Request) -> web.Response:
        self.attached_e164 = request.match_info["e164"]
        raw = await request.read()
        self.attached = json.loads(raw) if raw else None
        if self.refuse:
            return web.json_response(
                status=400,
                data={
                    "error": {
                        "message": self.refuse,
                        "type": "invalid_request",
                        "code": "invalid_request",
                        "doc_url": "https://getstream.io/agents/docs/api/errors/#invalid_request",
                    }
                },
            )
        return web.json_response(
            status=200,
            data={
                "trunk_id": "trunk-1",
                "route_id": "route-1",
                "sip_uri": "sip:trunk@sip.stream-io-api.com",
            },
        )

    async def _detach(self, request: web.Request) -> web.Response:
        self.detached_e164 = request.match_info["e164"]
        if self.refuse:
            return web.json_response(
                status=404,
                data={
                    "error": {
                        "message": self.refuse,
                        "type": "not_found",
                        "code": "not_found",
                        "doc_url": "https://getstream.io/agents/docs/api/errors/#not_found",
                    }
                },
            )
        return web.Response(status=204)

    async def _release(self, request: web.Request) -> web.Response:
        self.released_e164 = request.match_info["e164"]
        if self.refuse:
            return web.json_response(
                status=400,
                data={
                    "error": {
                        "message": self.refuse,
                        "type": "invalid_request",
                        "code": "invalid_request",
                        "doc_url": "https://getstream.io/agents/docs/api/errors/#invalid_request",
                    }
                },
            )
        return web.Response(status=204)


class TestPhone:
    @pytest.fixture
    async def router(self) -> AsyncIterator[Router]:
        fake = Router()
        server = TestServer(fake.app())
        await server.start_server()
        fake.url = str(server.make_url("")).rstrip("/")
        yield fake
        await server.close()

    @pytest.fixture
    def phone(self, router: Router) -> stream.Phone:
        return stream.Phone(url=router.url, customer_id="acme")

    async def test_every_term_of_the_call_reaches_the_router(
        self, router: Router, phone: stream.Phone
    ):
        await phone.calls.create(
            from_="+17195551234",
            to="+13035559876",
            session_id="support-line",
            ring_timeout=20.0,
            initial_digits="ww1234#",
            headers={"X-Ticket": "42"},
            custom={"reason": "callback"},
        )

        assert router.call_request is not None
        assert router.call_request["from"] == "+17195551234"
        assert router.call_request["to"] == "+13035559876"
        assert router.call_request["session_id"] == "support-line"
        assert router.call_request["ring_timeout_seconds"] == 20
        assert router.call_request["initial_digits"] == "ww1234#"
        assert router.call_request["headers"] == {"X-Ticket": "42"}
        assert router.call_request["custom"] == {"reason": "callback"}

    async def test_a_call_with_no_terms_asks_for_none_of_them(
        self, router: Router, phone: stream.Phone
    ):
        # Sending a zero ring timeout would ask every vendor to give up immediately.
        await phone.calls.create(from_="+17195551234", to="+13035559876")

        assert router.call_request is not None
        assert set(router.call_request) == {"from", "to"}

    async def test_what_comes_back_names_the_call_the_agent_has_to_join(
        self, router: Router, phone: stream.Phone
    ):
        phone_call = await phone.calls.create(
            from_="+17195551234", to="+13035559876", session_id="support-line"
        )

        assert phone_call.vendor_call_id == "CA123"
        assert phone_call.status == "queued"
        assert phone_call.vendor == "twilio"
        assert phone_call.session_id == "support-line"
        assert phone_call.call_id == "support-line"
        assert phone_call.call_type == "agent"
        assert phone_call.from_ == "+17195551234"
        assert phone_call.to == "+13035559876"

    async def test_a_refused_call_says_why(self, router: Router, phone: stream.Phone):
        # A vendor that cannot express one of the terms refuses the call, and the reason
        # is the only way a caller learns which term it was.
        router.refuse = "phone: bird cannot make a call with ring_timeout"

        with pytest.raises(RuntimeError, match="ring_timeout"):
            await phone.calls.create(
                from_="+17195551234", to="+13035559876", ring_timeout=20.0
            )

    async def test_voicemail_detection_reaches_the_router(
        self, router: Router, phone: stream.Phone
    ):
        await phone.calls.create(
            from_="+17195551234", to="+13035559876", detect_voicemail=True
        )

        assert router.call_request is not None
        assert router.call_request["detect_voicemail"] is True

    async def test_pressed_digits_reach_the_router_for_that_call_and_vendor(
        self, router: Router, phone: stream.Phone
    ):
        # The router finds the call by its vendor_call_id at the named vendor, and
        # refuses the request without the vendor.
        phone_call = await phone.calls.create(from_="+17195551234", to="+13035559876")

        await phone_call.press_digits("ww1#")

        assert router.pressed_call_id == "CA123"
        assert router.pressed == {"digits": "ww1#", "vendor": "twilio"}

    async def test_a_refused_key_press_says_why(
        self, router: Router, phone: stream.Phone
    ):
        phone_call = await phone.calls.create(from_="+17195551234", to="+13035559876")
        router.refuse = "phone: bird cannot press digits"

        with pytest.raises(RuntimeError, match="cannot press digits"):
            await phone_call.press_digits("1")

    async def test_a_transfer_rings_the_human_into_the_same_session(
        self, router: Router, phone: stream.Phone
    ):
        phone_call = await phone.calls.create(
            from_="+17195551234", to="+13035559876", session_id="session-1"
        )

        human = await phone_call.transfer(from_="+17195550000", to="+14155550000")

        assert router.transferred == {
            "from": "+17195550000",
            "to": "+14155550000",
            "session_id": "session-1",
        }
        assert human.vendor_call_id == "CA456"
        assert human.from_ == "+17195550000"
        assert human.to == "+14155550000"
        assert human.call_id == "session-1"

    async def test_a_transferred_call_can_be_transferred_again(
        self, router: Router, phone: stream.Phone
    ):
        phone_call = await phone.calls.create(
            from_="+17195551234", to="+13035559876", session_id="session-1"
        )
        human = await phone_call.transfer(from_="+17195550000", to="+14155550000")

        await human.transfer(from_="+17195550000", to="+16505550000")

        assert router.transferred is not None
        assert router.transferred["session_id"] == "session-1"

    async def test_a_call_without_a_session_is_not_sent_to_the_router(
        self, router: Router, phone: stream.Phone
    ):
        arriving = stream.InboundCall(call_id="phone-1", _backend=phone.backend)

        with pytest.raises(RuntimeError, match="attach the number again"):
            await arriving.transfer(from_="+17195550000", to="+14155550000")

        assert router.transferred is None

    async def test_a_refused_transfer_says_why(
        self, router: Router, phone: stream.Phone
    ):
        phone_call = await phone.calls.create(
            from_="+17195551234", to="+13035559876", session_id="session-1"
        )
        router.refuse = "phone: bird cannot transfer a call"

        with pytest.raises(RuntimeError, match="cannot transfer"):
            await phone_call.transfer(from_="+17195551234", to="+14155550000")

    async def test_a_client_makes_calls_on_its_own_router(self, router: Router):
        client = stream.Client(url=router.url, customer_id="acme")

        await client.phone.calls.create(from_="+17195551234", to="+13035559876")

        assert router.call_request == {"from": "+17195551234", "to": "+13035559876"}

    async def test_search_returns_both_offered_and_skipped_vendors(
        self, router: Router, phone: stream.Phone
    ):
        # Dropping `skipped` would answer a search for eight vendors as if only two exist.
        result = await phone.search(country="US", area_code="512")

        assert router.searched is not None
        assert router.searched["country"] == "US"
        assert router.searched["area_code"] == "512"
        assert len(result.numbers) == 1
        assert result.numbers[0].e164 == "+15125551234"
        assert result.numbers[0].vendor == "telnyx"
        assert len(result.skipped) == 1
        assert result.skipped[0].vendor == "twilio"
        assert result.skipped[0].reason == "cannot search by area_code"

    async def test_buy_returns_the_bought_number(
        self, router: Router, phone: stream.Phone
    ):
        bought = await phone.buy(vendor="telnyx", e164="+15125551234", country="US")

        assert router.bought == {
            "vendor": "telnyx",
            "e164": "+15125551234",
            "country": "US",
        }
        assert bought.e164 == "+15125551234"
        assert bought.vendor == "telnyx"

    async def test_attach_returns_the_trunk_route_and_sip_uri(
        self, router: Router, phone: stream.Phone
    ):
        attached = await phone.attach("+15125551234", allowed_ips=["192.0.2.0/24"])

        assert router.attached_e164 == "+15125551234"
        assert router.attached == {"allowed_ips": ["192.0.2.0/24"]}
        assert attached.trunk_id == "trunk-1"
        assert attached.route_id == "route-1"
        assert attached.sip_uri == "sip:trunk@sip.stream-io-api.com"

    async def test_attach_with_only_e164_sends_no_body(
        self, router: Router, phone: stream.Phone
    ):
        # No allowed_ips leaves the request body UNSET, so the router
        # must never see a JSON body for this call.
        attached = await phone.attach("+15125551234")

        assert router.attached_e164 == "+15125551234"
        assert router.attached is None
        assert attached.trunk_id == "trunk-1"
        assert attached.route_id == "route-1"
        assert attached.sip_uri == "sip:trunk@sip.stream-io-api.com"

    async def test_release_completes(self, router: Router, phone: stream.Phone):
        await phone.release("+15125551234")

        assert router.released_e164 == "+15125551234"

    async def test_detach_completes(self, router: Router, phone: stream.Phone):
        await phone.detach("+15125551234")

        assert router.detached_e164 == "+15125551234"

    async def test_a_refused_detach_says_why(self, router: Router, phone: stream.Phone):
        router.refuse = "phone: +15125551234 is not held"

        with pytest.raises(RuntimeError, match="is not held"):
            await phone.detach("+15125551234")

    async def test_a_refused_search_says_why(self, router: Router, phone: stream.Phone):
        router.refuse = "phone: bird cannot search by administrative_area"

        with pytest.raises(RuntimeError, match="administrative_area"):
            await phone.search(country="US", administrative_area="TX")

    def test_public_types_are_the_generated_ones(self):
        from stream_agents.plugins.stream._generated.models import (
            AttachedNumber,
            NumberSearchResult,
            PhoneCapability,
            PhoneNumber,
            PhoneNumberType,
            SessionVoicemail,
            SkippedVendor,
            VoicemailAction,
        )
        from stream_agents.core.phone import Voicemail

        assert stream.PhoneNumber is PhoneNumber
        assert stream.AttachedNumber is AttachedNumber
        assert stream.NumberSearchResult is NumberSearchResult
        assert stream.SkippedVendor is SkippedVendor
        assert stream.PhoneNumberType is PhoneNumberType
        assert stream.PhoneCapability is PhoneCapability
        assert stream.SessionVoicemail is SessionVoicemail
        assert stream.VoicemailAction is VoicemailAction
        assert stream.Voicemail is Voicemail
