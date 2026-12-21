"""A text agent that answers your questions in the terminal.

Type a question. Then press Enter. Jean replies in text, and uses `get_weather` when you
ask about the weather. Press Ctrl-D to quit.

    export STREAM_API_KEY=... STREAM_API_SECRET=...
    cd examples/text
    uv run text.py

Run the script from this directory. When the script runs `agent.sync()`, the SDK reads
the agent from `agents/jean`.
"""

import asyncio
import sys
import threading
from collections.abc import AsyncIterator

from stream_agents.core import Agent
from stream_agents.plugins import stream


async def get_weather(location: str) -> str:
    """Return the current weather for a location.

    Args:
        location: The city and state, for example Boulder, CO.
    """
    return f"It is 20 degrees and sunny in {location}."


async def read_questions() -> AsyncIterator[str]:
    """Yield each line you type, until you press Ctrl-D. Blank lines are skipped."""
    loop = asyncio.get_running_loop()
    lines: asyncio.Queue[str] = asyncio.Queue(maxsize=1)

    def read_stdin() -> None:
        for line in sys.stdin:
            asyncio.run_coroutine_threadsafe(lines.put(line), loop).result()
        asyncio.run_coroutine_threadsafe(lines.put(""), loop).result()

    # Read stdin in a daemon thread. When the script exits, Python does not wait for a
    # daemon thread. Because of this, the script stops immediately when you press Ctrl-C.
    threading.Thread(target=read_stdin, daemon=True).start()
    while line := await lines.get():
        if line.strip():
            yield line.strip()


async def ask(agent: Agent, question: str) -> None:
    """Send the question to the agent. Then print each part of the reply when it arrives."""
    async for event in agent.ask(question):
        if event.type == "agent_speech_delta":
            print(event.text, end="", flush=True)
        elif event.type == "agent_speech":
            print()
        elif event.type == "error":
            print(f"error: {event.error}", file=sys.stderr)


async def main() -> None:
    # Jean runs on Stream. `config` is the name of the agent on Stream. Use `model` to
    # select the LLM for this conversation.
    llm = stream.Accelerated(config="jean", model="llm-fast")

    # Register get_weather so that the LLM can use it. The tool runs in this
    # process. Stream accepts only a tool that is in a tool group. In agent.yaml, the tool
    # group `weather` contains get_weather.
    llm.register_function()(get_weather)

    agent = Agent(
        config="jean",
        llm=llm,
        instructions="You are Jean, a friendly assistant. Keep answers to a sentence or two.",
        # Stream adds the label customer_id=123 to the cost of each request. Jean recalls
        # only the memories of the user 123.
        cost_tracking={"customer_id": "123"},
        memory_filter={"user_id": "123"},
    )

    # Upload agents/jean to Stream. Jean then uses the tool group from agents/jean in
    # this conversation. If the files are the same as they were at the last sync,
    # the SDK sends no data to Stream.
    await agent.sync()

    # Start a text conversation. Jean does not join a call. The conversation ends at
    # the end of the block.
    async with agent.chat():
        print("Ask Jean something. Press Ctrl-D to quit.")
        async for question in read_questions():
            await ask(agent, question)


if __name__ == "__main__":
    asyncio.run(main())
