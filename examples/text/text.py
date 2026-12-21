"""A text agent that answers questions in the terminal and calls the get_weather tool.

The agent answers in text only: no call is joined, and nothing is transcribed or spoken.
It has the same instructions, skills and tools that it would have on a call.

Run it from this directory, because the agent's configuration is read from agents/jean:

    export STREAM_API_KEY=... STREAM_API_SECRET=...
    cd examples/text
    uv run text.py
"""

import asyncio
import sys

from stream_agents.core import Agent
from stream_agents.plugins import stream


async def get_weather(location: str) -> str:
    """Get the current weather for a location.

    Args:
        location: the city and state, e.g. Boulder, CO.
    """
    return f"It is 20 degrees and sunny in {location}."


async def answer(agent: Agent, question: str) -> None:
    """Ask the agent a question and print the reply as it arrives."""
    async for event in agent.ask(question):
        if event.type == "agent_speech_delta":
            print(event.text, end="", flush=True)
        elif event.type == "agent_speech":
            print()
        elif event.type == "error":
            print(f"error: {event.error}", file=sys.stderr)


async def main() -> None:
    llm = stream.Accelerated(config="jean", model="llm-fast")
    llm.register_function()(get_weather)

    agent = Agent(
        config="jean",
        llm=llm,
        instructions="You are Jean, a friendly assistant. Keep answers to a sentence or two.",
        cost_tracking={"customer_id": "123"},
        memory_filter={"user_id": "123"},
    )
    await agent.sync()

    async with agent.chat():
        print("Ask Jean something. Ctrl-D to leave.")
        while True:
            line = await asyncio.to_thread(sys.stdin.readline)
            if not line:
                break
            question = line.strip()
            if question:
                await answer(agent, question)


if __name__ == "__main__":
    asyncio.run(main())
