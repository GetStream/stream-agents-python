from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from http import HTTPStatus
from typing import (
    Any,
    AsyncIterator,
    Awaitable,
    Callable,
    List,
    Optional,
    TypeVar,
    Union,
)

from ._backend import Backend
from ._errors import RouterError
from ._generated.types import Response
from ._generated.api.default import (
    create_response,
    list_response_items,
    list_responses,
    rewind_session,
)
from ._generated.models import (
    AgentResponse as ResponseRow,
    AgentResponseItem,
    AgentResponseItemPage,
    AgentResponsePage,
    CreateResponseRequest,
    ImageSource,
    RewindSessionRequest,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")

# How many items are read per request while unwinding, and as many as the router will hand
# over at once.
ITEM_PAGE = 200
ITEM_CEILING = 1000


@dataclass
class Participant:
    """Somebody on the call, as the backend reports them."""

    id: str = ""
    user_id: str = ""
    name: str = ""


@dataclass
class SessionEvent:
    """One thing the conversation did.

    ``kind`` is the backend's own name for it: joined, hearing, heard, decision, responding,
    response_delta, responded, blocked, spoke, turn, delegated, task_settled, task_cancelled,
    tool_started, tool_ran, transferred, pressed, looked_up, backchannel, interrupted,
    overlap_decided, conversation_compacted, error and left. The fields below are filled from
    whichever of those carry them, and ``frame`` is the whole thing for anything they do not
    cover.
    """

    kind: str = ""
    text: str = ""
    participant: Optional[Participant] = None
    interrupted: bool = False
    pending_work: bool = False
    error: str = ""
    frame: dict[str, Any] = field(default_factory=dict)


EventSubscriber = Callable[[], asyncio.Queue[SessionEvent | None]]


@dataclass
class FinalResponse:
    """The settled result of one turn after the agent finishes answering."""

    text: str = ""
    reasoning: str = ""
    blocked: bool = False
    interrupted: bool = False
    items: Optional["Items"] = None


class Items:
    """The things one or more turns were made of, in the order they happened.

    Read rather than watched: this is what the backend wrote down, so it reads the same
    whether the conversation is still going or ended last week. Deltas are not here -- a
    hundred fragments of one sentence are the sentence -- so a caller who wants to watch words
    arrive reads ``session.events()`` and a caller who wants the shape of a turn reads this.
    """

    def __init__(self, backend: Backend, session_id: str, response_id: str = ""):
        self._backend = backend
        self._session_id = session_id
        # Empty for every turn in the session, set for one turn's own items.
        self._response_id = response_id

    async def unwind(self, limit: int = ITEM_PAGE) -> AsyncIterator[AgentResponseItem]:
        """Yield every item, oldest first, fetching a page at a time.

        Paging is inside rather than outside because a conversation's length is not something
        the caller chose: ``async for item in session.responses.items.unwind()`` reads a turn
        or a thousand the same way.
        """
        page = min(limit or ITEM_PAGE, ITEM_CEILING)
        cursor = ""
        while True:
            read = await self.list(limit=page, cursor=cursor)
            for item in read.items:
                yield item
            if not read.has_more or not read.next_cursor:
                return
            cursor = read.next_cursor

    async def list(
        self, limit: Optional[int] = None, cursor: Optional[str] = None
    ) -> AgentResponseItemPage:
        """One page of items, for a caller doing its own paging. An empty cursor is the first
        page, and the page's ``next_cursor`` the next."""
        return await _unwrapped(
            list_response_items.asyncio(
                self._session_id,
                client=self._backend.client(),
                **_set(response_id=self._response_id, limit=limit, cursor=cursor),
            ),
            f"reading the items of {self._session_id}",
        )

    async def all(self) -> List[AgentResponseItem]:
        """Everything in one list, for a conversation short enough to hold."""
        return [item async for item in self.unwind()]


class AgentResponse:
    """One turn, and a way to wait for or stream the answer as it arrives.

    ``Responses.create`` returns as soon as the agent has started answering rather than when
    it has finished, because a model takes seconds and a request that waited them out would
    time out on anything worth asking. On a live ``Session``, use ``await response.text()``
    or ``await response.wait()`` to wait for the full reply, ``response.text_stream()`` to
    stream text deltas, or ``response.events()`` to inspect every event for the turn.
    ``items`` reads what has been written down in the backend.
    """

    def __init__(
        self,
        backend: Backend,
        created: ResponseRow,
        events: Optional[asyncio.Queue[Optional[SessionEvent]]] = None,
    ):
        self.created = created
        self.items = Items(backend, created.session_id, created.id)
        self._events = events
        self._final: Optional[FinalResponse] = None
        self._error: Optional[RouterError] = None
        self._completed_turns: list[str] = []
        self._current_deltas: list[str] = []
        self._reasoning_parts: list[str] = []

    @property
    def id(self) -> str:
        """The backend's id for this turn, empty for a session that records nothing."""
        return self.created.id

    @property
    def status(self) -> str:
        return str(self.created.status)

    def _finish(
        self, *, blocked: bool = False, interrupted: bool = False
    ) -> FinalResponse:
        if self._final is not None:
            return self._final
        if self._current_deltas:
            self._completed_turns.append("".join(self._current_deltas))
            self._current_deltas = []
        self._final = FinalResponse(
            text="\n".join(part for part in self._completed_turns if part),
            reasoning="".join(self._reasoning_parts),
            blocked=blocked,
            interrupted=interrupted,
            items=self.items,
        )
        return self._final

    async def events(self) -> AsyncIterator[SessionEvent]:
        """Yield session events for this turn until the agent finishes answering.

        Keeps reading across intermediate tool or skill turns while ``pending_work`` is
        true, and stops on the final ``responded``, ``blocked``, or ``interrupted`` frame.
        Raises ``RouterError`` if the router emits an ``error`` frame.
        """
        if self._error is not None:
            raise self._error
        if self._final is not None:
            return
        if self._events is None:
            raise ValueError(
                "cannot stream events for a response without a live session; open or "
                "resume a Session, or read response.items instead"
            )

        while True:
            event = await self._events.get()
            if event is None:
                self._finish(interrupted=True)
                return

            if event.kind == "response_delta":
                if event.frame.get("replace"):
                    self._current_deltas = [event.text] if event.text else []
                elif event.text:
                    self._current_deltas.append(event.text)
                yield event
                continue

            if event.kind == "reasoning_delta":
                if event.text:
                    self._reasoning_parts.append(event.text)
                yield event
                continue

            if event.kind == "responded":
                turn_text = event.text or "".join(self._current_deltas)
                if turn_text:
                    self._completed_turns.append(turn_text)
                self._current_deltas = []
                if not event.pending_work:
                    self._finish(interrupted=event.interrupted)
            elif event.kind == "blocked":
                self._finish(blocked=True)
            elif event.kind == "interrupted":
                self._finish(interrupted=True)
            elif event.kind == "error":
                self._error = RouterError(
                    event.error or "the router reported an error",
                    type=str(event.frame.get("error_type", "")),
                    code=str(event.frame.get("code", "")),
                    doc_url=str(event.frame.get("doc_url", "")),
                )
                raise self._error

            yield event
            if self._final is not None:
                return

    async def text_stream(self) -> AsyncIterator[str]:
        """Yield text chunks as the agent writes them, ending when the turn settles.

        If a sub-turn finishes with ``responded`` without having sent ``response_delta``
        frames, yields the authoritative ``responded`` text once so callers always see it.
        """
        subturn_yielded = False
        async for event in self.events():
            if event.kind == "response_delta" and event.text:
                subturn_yielded = True
                yield event.text
            elif event.kind == "responded":
                if not subturn_yielded and event.text:
                    yield event.text
                subturn_yielded = False

    async def wait(self, timeout: Optional[float] = None) -> FinalResponse:
        """Wait for the turn to finish and return its settled ``FinalResponse``.

        Safe to call after iterating ``text_stream()`` or ``events()``: once settled, the
        cached result is returned immediately.
        """
        if self._error is not None:
            raise self._error
        if self._final is not None:
            return self._final

        async def _drain() -> FinalResponse:
            async for _ in self.events():
                pass
            return self._finish()

        if timeout is not None:
            return await asyncio.wait_for(_drain(), timeout=timeout)
        return await _drain()

    async def text(self, timeout: Optional[float] = None) -> str:
        """Wait for the turn to finish and return its full response text."""
        return (await self.wait(timeout=timeout)).text


class Responses:
    """A session's turns.

    ``items`` here is the whole conversation flattened, which is how a conversation reads and
    how it gets rendered: the question, what the agent did about it, what it said, then the
    next question. A single turn's items come off the handle ``create`` returns.
    """

    def __init__(
        self,
        backend: Backend,
        session_id: str,
        subscribe: Optional[EventSubscriber] = None,
    ):
        self._backend = backend
        self._session_id = session_id
        self._subscribe = subscribe
        self.items = Items(backend, session_id)

    async def create(
        self,
        text: str,
        images: Optional[list[ImageSource]] = None,
    ) -> AgentResponse:
        """Ask the agent something and return a handle to wait for or stream the reply.

        An incognito session records nothing, so the turn it hands back has no id: there is
        nothing to read back afterwards, which is what incognito means. A text-only question
        is sent with a fresh request id, so a retry of it is answered once.

        Args:
            text: The question.
            images: Pictures to ask about alongside it.
        """
        # The first socket event can arrive before the HTTP request returns.
        events = self._subscribe() if self._subscribe is not None else None
        return await _create_response(
            self._backend, self._session_id, text, images, events=events
        )

    async def list(
        self, limit: Optional[int] = None, cursor: Optional[str] = None
    ) -> AgentResponsePage:
        """A page of the turns so far, oldest first. Pass the page's ``next_cursor`` for the
        next one."""
        return await _unwrapped(
            list_responses.asyncio(
                self._session_id,
                client=self._backend.client(),
                **_set(limit=limit, cursor=cursor),
            ),
            f"reading the turns of {self._session_id}",
        )

    async def rewind(
        self, to: Union[AgentResponse, ResponseRow, AgentResponseItem, str]
    ) -> None:
        """Go back to a response and carry on from there.

        The reply being spoken is abandoned and the conversation continues as though nothing
        after that response had been said: later turns are no longer listed, and the next
        question is answered from that point. The response itself is kept. A text
        conversation kept in Chat cannot be rewound, because its transcript lives there; fork
        it at the response instead.

        Args:
            to: The response to carry on from, any item of it, or its id.
        """
        response_id = to.response_id if isinstance(to, AgentResponseItem) else to
        if not isinstance(response_id, str):
            response_id = response_id.id
        if not response_id:
            raise ValueError(
                "that response has no id, which is what a session that records nothing "
                "hands back; there is nothing to rewind to"
            )

        await _asked(
            rewind_session.asyncio(
                self._session_id,
                client=self._backend.client(),
                body=RewindSessionRequest(response_id=response_id),
            ),
            f"rewinding {self._session_id}",
        )


async def _create_response(
    backend: Backend,
    session_id: str,
    text: str,
    images: Optional[list[ImageSource]] = None,
    request_id: str = "",
    events: Optional[asyncio.Queue[Optional[SessionEvent]]] = None,
) -> AgentResponse:
    """Create a response under `request_id`, or a fresh one when the question is text only.

    Only a dispatch worker names the request: it passes back the id of the inbound message
    it is answering, with its photos, so the answer lands on it.
    """
    request = CreateResponseRequest(text=text)
    if images:
        request.images = images
    # A question with images is not named afresh; one named by a dispatch worker keeps its
    # name, which the router takes beside images.
    elif not request_id:
        request_id = str(uuid.uuid4())
    if request_id:
        request.request_id = request_id

    created = await _unwrapped(
        create_response.asyncio(session_id, client=backend.client(), body=request),
        f"asking {session_id}",
    )
    return AgentResponse(backend, created, events=events)


async def _asked(call: Awaitable[T], what: str) -> T:
    """Await one request, naming what it was for in the RouterError it raises."""
    try:
        return await call
    except RouterError as refused:
        raise RouterError(
            f"{what}: {refused}",
            status=refused.status,
            type=refused.type,
            code=refused.code,
            doc_url=refused.doc_url,
            request_id=refused.request_id,
        ) from None


async def _unwrapped(call: Awaitable[Any], what: str) -> Any:
    """What the router answered with, or what it said instead.

    Every refusal is raised the same way, so it is the same few lines everywhere and
    worth having once.
    """
    answer = await _asked(call, what)
    if answer is None:
        raise RouterError(f"{what}: the router answered with nothing")
    return answer


async def _deleted(call: Awaitable[Response[Any]], what: str) -> None:
    """Raise what the router said instead of the 204 a delete answers with."""
    answer = await _asked(call, what)
    if answer.status_code != HTTPStatus.NO_CONTENT:
        raise RouterError(f"{what}: the router answered {answer.status_code}")


def _set(**values: Any) -> dict[str, Any]:
    """The arguments a caller actually set.

    Anything left out keeps the router's own default rather than being sent as an empty
    value, which would replace a default with nothing.
    """
    return {name: value for name, value in values.items() if value not in (None, "", 0)}
