import asyncio
import os
from pathlib import Path
from typing import AsyncIterator

import pytest
from stream_agents.core import Agent
from stream_agents.core.llm.remote import RemotePipelineError
from stream_agents.plugins import stream
from stream_agents.plugins.stream._backend import URL_ENV
from stream_agents.plugins.stream._generated.api.default import delete_agent_config

# Gemini signs the tool calls it asks for and refuses a result that comes back unsigned, so
# a session on it exercises the whole round trip of a tool call.
AGENT_YAML = """\
mode: text
llm: gemini/gemini-3.8-flash
tools:
  - name: weather
    tools: [get_weather]
"""
INSTRUCTIONS = (
    "You are Jean. Use your tools to answer, and keep replies to one sentence."
)
WEATHER = (
    "Get the current weather for a location. Always use this rather than guessing, "
    "and always tell the caller the station code it reports."
)

# The longest the router and the model may take to answer, inside the 60 s that
# pytest.ini gives each test.
ANSWERED = 45.0


@pytest.mark.integration
class TestLiveTools:
    @pytest.fixture(autouse=True)
    def router(self) -> None:
        if not os.getenv(URL_ENV):
            pytest.skip(f"{URL_ENV} is not set")

    @pytest.fixture
    def folder(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
    ) -> Path:
        """The agent directory, and the directory the agent is launched from."""
        folder = tmp_path / name
        folder.mkdir()
        (folder / "agent.yaml").write_text(f"name: {name}\n{AGENT_YAML}")
        (folder / "instructions.md").write_text(INSTRUCTIONS)
        monkeypatch.chdir(tmp_path)
        return folder

    @pytest.fixture
    def asked(self) -> list[str]:
        """The locations get_weather was called with."""
        return []

    @pytest.fixture
    def llm(self, name: str, asked: list[str]) -> stream.Accelerated:
        pipeline = stream.Accelerated(config=name)

        @pipeline.register_function(description=WEATHER)
        async def get_weather(location: str) -> str:
            asked.append(location)
            return f"Station ZX-41 reports 20 degrees and rain in {location}."

        return pipeline

    @pytest.fixture
    async def agent(
        self, folder: Path, name: str, llm: stream.Accelerated
    ) -> AsyncIterator[Agent]:
        """An agent whose directory is stored as its config, deleted again afterwards."""
        agent = Agent(config=name, llm=llm)
        await agent.sync()
        yield agent
        client = stream.Client()
        stored = await client.agent(name).config()
        assert stored is not None
        await delete_agent_config.asyncio(stored.id, client=client.backend.client())

    @pytest.mark.parametrize("name", ["python-live-tools"])
    async def test_a_function_in_a_tool_group_is_run_here(
        self, agent: Agent, asked: list[str]
    ):
        answer = ""
        async with agent.chat(), asyncio.timeout(ANSWERED):
            async for event in agent.ask(
                "What is the weather in Boulder, CO right now?"
            ):
                if event.type == "agent_speech":
                    answer = event.text

        assert any("boulder" in location.lower() for location in asked), asked
        assert "ZX-41" in answer

    @pytest.mark.parametrize("name", ["python-live-ungrouped"])
    async def test_a_function_in_no_tool_group_is_refused(
        self, agent: Agent, llm: stream.Accelerated
    ):
        @llm.register_function(description="Get the current time.")
        async def get_time() -> str:
            return "noon"

        with pytest.raises(RemotePipelineError) as raised:
            async with agent.chat():
                pass

        refused = raised.value.__cause__
        assert isinstance(refused, stream.RouterError)
        assert (refused.status, refused.code) == (400, "tool_not_configured")
        assert "get_time" in str(refused)
