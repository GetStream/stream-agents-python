"""A text agent that you chat with in the terminal.

Type a question and press Enter. Jean replies in text, and calls `get_weather` when you
ask about the weather. Press Ctrl-D to quit.

    export STREAM_API_KEY=... STREAM_API_SECRET=...
    cd examples/text
    uv run text.py

Run it from this directory: `agent.sync()` looks for the agent in `agents/jean`.
"""

import asyncio
import sys
from collections.abc import AsyncIterator

from stream_agents.core import Agent
from stream_agents.plugins import stream


async def get_weather(location: str) -> str:
    """Get the current weather for a location.

    Args:
        location: the city and state, e.g. Boulder, CO.
    """
    return f"It is 20 degrees and sunny in {location}."


async def read_questions() -> AsyncIterator[str]:
    """Yield each line you type, until you press Ctrl-D. Blank lines are skipped."""
    while True:
        line = await asyncio.to_thread(sys.stdin.readline)
        if not line:
            return
        if line.strip():
            yield line.strip()


async def print_reply(agent: Agent, question: str) -> None:
    """Send the question to the agent and print the reply as it arrives."""
    async for event in agent.ask(question):
        if event.type == "agent_speech_delta":
            print(event.text, end="", flush=True)
        elif event.type == "agent_speech":
            print()
        elif event.type == "error":
            print(f"error: {event.error}", file=sys.stderr)


async def main() -> None:
    # The model runs on Stream. `config` names the agent to start from, and `model`
    # overrides the model it answers with.
    llm = stream.Accelerated(config="jean", model="llm-fast")

    # Register get_weather so that the model can call it. The call runs here, in this
    # process. Stream refuses a tool that no tool group contains, so agent.yaml adds it to
    # the `weather` group.
    llm.register_function()(get_weather)

    agent = Agent(
        config="jean",
        llm=llm,
        instructions="You are Jean, a friendly assistant. Keep answers to a sentence or two.",
        # Label the spend with a customer ID, and keep Jean's memories under user 123.
        cost_tracking={"customer_id": "123"},
        memory_filter={"user_id": "123"},
    )

    # Upload agents/jean to Stream, so that the conversation uses its tool group. If the
    # files haven't changed since the last sync, nothing is sent.
    await agent.sync()

    # Start a text conversation: Jean doesn't join a call. The conversation ends when
    # the block exits.
    async with agent.chat():
        print("Ask Jean something. Press Ctrl-D to leave.")
        async for question in read_questions():
            await print_reply(agent, question)


if __name__ == "__main__":
    asyncio.run(main())
