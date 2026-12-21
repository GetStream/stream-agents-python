"""A voice agent that joins a Stream call and prints a link that opens the call in a browser.

The router runs the whole voice pipeline: it joins the call, transcribes the caller,
answers and speaks. This process runs the get_weather tool and sets the agent's
configuration.

The program prints what the caller and the agent say to stdout. These lines contain the
caller's speech as plain text, so keep them out of any output that is stored.

Run it from this directory, because the agent's configuration is read from agents/jean:

    export STREAM_API_KEY=... STREAM_API_SECRET=...
    cd examples/voice
    uv run voice.py

The link opens Stream's video demo page. Set EXAMPLE_BASE_URL to open a different
deployment of that page.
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
    """Create a link that a person opens in a browser to join the call and talk to the agent.

    The link contains a token that lets anyone who has the link join the call, so keep the
    link out of logs.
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
    llm = stream.Accelerated(
        config="jean",
        stt="deepgram/flux-general-en",
        tts="cartesia/sonic-preview",
        model="gemini/gemini-3.8-flash",
        greeting="Hey, I'm Jean. What can I do for you?",
    )
    llm.register_function()(get_weather)

    edge = getstream.Edge()
    agent = Agent(
        config="jean",
        edge=edge,
        llm=llm,
        instructions="You are Jean, a voice assistant. Be brief and warm, and answer in one or two sentences.",
    )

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

    await agent.sync()

    call_id = str(uuid4())
    print("joining a Stream call")
    async with agent.join(call_id, participant_wait_timeout=0):
        print()
        print("  Open this link to talk to Jean:")
        print(f"  {create_call_link(edge, call_id)}")
        print()
    print("the call ended")


if __name__ == "__main__":
    asyncio.run(main())
