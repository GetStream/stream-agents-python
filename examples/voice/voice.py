"""A voice agent that talks with you on a Stream call in your browser.

Jean joins a new call. The script prints a link to the call. Open the link. Then talk to
Jean. Ask about the weather to see Jean use `get_weather`.

Stream runs speech-to-text, the LLM and text-to-speech. Only the tool runs in this
process. The script prints the conversation to stdout.

    export STREAM_API_KEY=... STREAM_API_SECRET=...
    cd examples/voice
    uv run voice.py

Run the script from this directory. When the script runs `agent.sync()`, the SDK reads
the agent from `agents/jean`. Set `EXAMPLE_BASE_URL` to open the link on a different
deployment of the demo page.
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
    """Return the current weather for a location.

    Args:
        location: The city and state, for example Boulder, CO.
    """
    return f"It is 20 degrees and sunny in {location}."


def create_call_link(edge: getstream.Edge, call_id: str) -> str:
    """Create a link to open the call on the demo page of Stream Video.

    The link contains a user token. Do not write the link to logs.
    """
    base_url = os.environ.get("EXAMPLE_BASE_URL") or "https://getstream.io/video/demos"
    query_params = {
        "api_key": edge.client.api_key,
        "token": edge.client.create_token(f"monitor-{call_id}", expiration=3600),
        "type": "agent",
        "skip_lobby": "true",
        "user_name": "Monitor",
    }
    return f"{base_url.rstrip('/')}/join/{call_id}?{urlencode(query_params)}"


async def main() -> None:
    # Stream runs the speech-to-text model, the LLM and the text-to-speech model. When
    # Jean joins the call, Jean says the greeting exactly as it is written here. The LLM
    # does not change the greeting.
    llm = stream.Accelerated(
        config="jean",
        stt="deepgram/flux-general-en",
        tts="cartesia/sonic-preview",
        model="gemini/gemini-3.8-flash",
        greeting="Hey, I'm Jean. What can I do for you?",
    )

    # Register get_weather so that the LLM can use it. The tool runs in this
    # process. Stream accepts only a tool that is in a tool group. In agent.yaml, the tool
    # group `weather` contains get_weather.
    llm.register_function()(get_weather)

    # The edge connects the agent to Stream Video. The script uses the client of the
    # edge to read the API key and to create the token for the link.
    edge = getstream.Edge()
    agent = Agent(
        config="jean",
        edge=edge,
        llm=llm,
        instructions="You are Jean, a voice assistant. Be brief and warm, and answer in one or two sentences.",
    )

    # Print a line when a caller joins the call, when the caller speaks, and when Jean
    # replies. Print each error to stderr.
    @agent.events.subscribe
    async def on_participant_joined(event: ParticipantJoinedEvent) -> None:
        participant = event.participant
        print(f"{participant.name or participant.user_id} is on the call")

    @agent.events.subscribe
    async def on_user_transcript(event: UserTranscriptEvent) -> None:
        print(f"caller: {event.text}")

    @agent.events.subscribe
    async def on_llm_response(event: LLMResponseFinalEvent) -> None:
        if event.text:
            print(f"jean:   {event.text}")

    @agent.events.subscribe
    async def on_llm_error(event: LLMErrorEvent) -> None:
        print(f"error: {event.error_message}", file=sys.stderr)

    # Upload agents/jean to Stream. Jean then uses the tool group and the subagent from
    # agents/jean on this call. If the files are the same as they were at the last sync,
    # the SDK sends no data to Stream.
    await agent.sync()

    # Use a new call ID, so that each run has a new call.
    call_id = str(uuid4())
    print("Jean joins a new Stream call.")
    # Create the call. Then make Jean join the call. With participant_wait_timeout=0, the script
    # prints the link immediately and does not wait for a caller to join. At the end of
    # the block, the script waits until the call ends.
    async with agent.join(call_id, participant_wait_timeout=0):
        print()
        print("  Open this link to talk to Jean:")
        print(f"  {create_call_link(edge, call_id)}")
        print()
    print("The call ended.")


if __name__ == "__main__":
    asyncio.run(main())
