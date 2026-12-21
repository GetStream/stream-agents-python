"""A voice agent that you talk to on a Stream call from your browser.

The script puts Jean on a new call and prints a link to it. Open the link and start
talking, and ask about the weather to see Jean call `get_weather`. Speech-to-text, the
model and text-to-speech run on Stream; only the tool runs in this process. The
conversation is printed to stdout as it happens.

    export STREAM_API_KEY=... STREAM_API_SECRET=...
    cd examples/voice
    uv run voice.py

Run it from this directory: `agent.sync()` looks for the agent in `agents/jean`. Set
`EXAMPLE_BASE_URL` to open the link on another deployment of the demo page.
"""

import asyncio
import os
import sys
from urllib.parse import urlencode
from uuid import uuid4

from stream_agents.core import Agent
from stream_agents.core.agents.events import UserTranscriptEvent
from stream_agents.core.edge.events import ParticipantJoinedEvent
from stream_agents.core.llm.events import LLMErrorEvent, LLMResponseFinalEvent
from stream_agents.plugins import getstream, stream


async def get_weather(location: str) -> str:
    """Get the current weather for a location.

    Args:
        location: the city and state, e.g. Boulder, CO.
    """
    return f"It is 20 degrees and sunny in {location}."


def create_call_link(edge: getstream.Edge, call_id: str) -> str:
    """Create a link that opens the call on the Stream video demo page.

    The link contains a user token, so don't log it.
    """
    base = os.environ.get("EXAMPLE_BASE_URL") or "https://getstream.io/video/demos"
    params = {
        "api_key": edge.client.api_key,
        "token": edge.client.create_token(f"monitor-{call_id}", expiration=3600),
        "type": "agent",
        "skip_lobby": "true",
        "user_name": "Monitor",
    }
    return f"{base.rstrip('/')}/join/{call_id}?{urlencode(params)}"


async def main() -> None:
    # The whole voice pipeline runs on Stream: speech-to-text, the model and
    # text-to-speech. Jean says the greeting as soon as it joins, without the model.
    llm = stream.Accelerated(
        config="jean",
        stt="deepgram/flux-general-en",
        tts="cartesia/sonic-preview",
        model="gemini/gemini-3.8-flash",
        greeting="Hey, I'm Jean. What can I do for you?",
    )

    # Register get_weather so that the model can call it. The call runs here, in this
    # process. Stream refuses a tool that no tool group contains, so agent.yaml adds it to
    # the `weather` group.
    llm.register_function()(get_weather)

    # The connection to Stream Video. create_call_link uses its API key and signs the
    # token for the link.
    edge = getstream.Edge()
    agent = Agent(
        config="jean",
        edge=edge,
        llm=llm,
        instructions="You are Jean, a voice assistant. Be brief and warm, and answer in one or two sentences.",
    )

    # Print what happens on the call: who joins, what the caller says, what Jean
    # replies, and errors.
    @agent.events.subscribe
    async def on_joined(event: ParticipantJoinedEvent) -> None:
        participant = event.participant
        print(f"{participant.name or participant.user_id} is on the call")

    @agent.events.subscribe
    async def on_heard(event: UserTranscriptEvent) -> None:
        print(f"caller: {event.text}")

    @agent.events.subscribe
    async def on_responded(event: LLMResponseFinalEvent) -> None:
        if event.text:
            print(f"jean:   {event.text}")

    @agent.events.subscribe
    async def on_error(event: LLMErrorEvent) -> None:
        print(f"error: {event.error_message}", file=sys.stderr)

    # Upload agents/jean to Stream, so that the call uses its tool group and subagent.
    # If the files haven't changed since the last sync, nothing is sent.
    await agent.sync()

    # Each run gets a new call.
    call_id = str(uuid4())
    print("joining a Stream call")
    # Create the call and put Jean on it. With participant_wait_timeout=0, the link is
    # printed right away instead of after someone joins. When the block exits, it waits
    # until the call ends.
    async with agent.join(call_id, participant_wait_timeout=0):
        print()
        print("  Open this link to talk to Jean:")
        print(f"  {create_call_link(edge, call_id)}")
        print()
    print("the call ended")


if __name__ == "__main__":
    asyncio.run(main())
