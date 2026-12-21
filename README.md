# Stream Agents Python SDK

<p align="center">
  <a href="https://github.com/GetStream/stream-agents-python/actions/workflows/ci-python.yml"><img src="https://github.com/GetStream/stream-agents-python/actions/workflows/ci-python.yml/badge.svg" alt="CI" /></a>
  <a href="https://pypi.org/project/stream-agents/"><img src="https://img.shields.io/pypi/v/stream-agents" alt="PyPI" /></a>
  <a href="https://www.python.org"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB" alt="Python 3.11+" /></a>
</p>

The Python SDK for [Stream Agents](https://github.com/GetStream/Agents), an open source framework
for text and voice agents.

* **Build quickly.** Build agents for support, legal, healthcare and other domains. Give your
  coding agent the Stream skills from [getstream.io/SKILL.md](https://getstream.io/SKILL.md).
* **Sovereign AI.** You are not locked in to one model, database or memory provider. Change
  to a better model when it is released, to a cheaper open model, or to your own model.
* **Performance and edge.** The backend is written in Go. The hosted version runs on an edge
  network around the world and uses WARP for fast audio.

## Quick Links

- [Quickstart](https://getstream.io/agents/docs/quickstart/?server=python): build an agent and
  connect an app to it
- [Documentation](https://getstream.io/agents/docs/?server=python): agents, sessions, tools,
  connectors and auth
- [Tool calling and dispatch](https://getstream.io/agents/docs/tool-calling-and-dispatch/?server=python)
- [Examples](https://github.com/GetStream/stream-agents-python#more-examples)
- [Python SDK guide](https://getstream.io/agents/docs/python/?server=python)
- [getstream.io/SKILL.md](https://getstream.io/SKILL.md): skills that teach Claude Code, Cursor
  or Codex to build with Stream
- [MCP server](https://getstream.io/cli/docs/mcp/): gives your coding agent access to your Stream
  apps

## Installation

```bash
uv add stream-agents
```

## Requirements

- Python 3.11 or later
- The API key and secret of a Stream app

## Quickstart

### 1. Set the credentials

Export the API key and secret of your Stream app:

```bash
export STREAM_API_KEY=your_api_key
export STREAM_API_SECRET=your_api_secret
```

### 2. Create an agent and open a session

Create the directory `agents/myagent` with an `agent.yaml` file:

```yaml
name: myagent
description: A support agent that answers questions about orders.
```

Put the system prompt in `agents/myagent/instructions.md`. Then sync the agent and open a
session:

```python
import asyncio

from stream_agents.plugins import stream


async def main() -> None:
    await stream.sync_agent("myagent")

    client = stream.Client()
    session = await client.agent("myagent").sessions.create()
    try:
        pass  # Add the code of the next steps here.
    finally:
        await session.close()


asyncio.run(main())
```

`sync_agent` finds the directory `agents/myagent` in the current directory or a parent
directory and uploads it to Stream. New sessions use it.

### 3. Send a message

Ask the agent a question and print the reply as it arrives:

```python
response = await session.responses.create("Where is order 1042?")
async for text in response.text_stream():
    print(text, end="", flush=True)
print()
```

### 4. Add a tool

Tools are async Python functions. The type hints and the `Args` section of the docstring
describe the tool's arguments, and the first part of the docstring describes the tool. To add
constraints, such as a pattern or a range, annotate an argument with Pydantic's `Field`, or use
one Pydantic model as the only argument.

```python
from stream_agents.core.llm import FunctionRegistry

tools = FunctionRegistry()


@tools.register()
async def lookup_order(order_id: str) -> str:
    """Look up an order by its number.

    Args:
        order_id: the order number, such as 1042.
    """
    return f"Order {order_id} shipped yesterday."


# This replaces the sessions.create call from step 2.
session = await client.agent("myagent").sessions.create(tools=tools)
```

Then add the tool to a tool group in `agent.yaml`:

```yaml
tools:
  - name: orders
    tools: [lookup_order]
```

When the model calls `lookup_order`, the SDK calls the function and sends the result back to
the model. The function runs in your service, so a tool can read your database or call your
internal APIs. If no tool group contains the tool, `sessions.create` raises `RouterError` with
status 400 and code `tool_not_configured`. See
[Tool calling and dispatch](https://getstream.io/agents/docs/tool-calling-and-dispatch/?server=python).

### 5. Call the agent

`voice.start` makes the agent join the Stream call of the session, `agent:<session id>`. Send
the session ID to your client app. The app joins the same call with a user token (step 6) and
talks to the agent:

```python
await session.voice.start()
print(session.id)

async for _ in session.events():
    pass
```

`events` ends when the conversation ends, so the agent stays on the call until then.

### 6. Create a user token

Client SDKs connect to Stream as a user, with a user token. Create the token on your backend: the
app's secret signs it, and the secret must not reach the device.

```python
token = client.create_user_token("user-42")
print(token)
```

## More Examples

- [text](https://github.com/GetStream/stream-agents-python/tree/main/examples/text): a text
  agent that answers questions in the terminal and calls the `get_weather` tool.
- [voice](https://github.com/GetStream/stream-agents-python/tree/main/examples/voice): a voice
  agent that joins a Stream call and prints a link that opens the call in a browser.
- [mcp_plugins](https://github.com/GetStream/stream-agents-python/tree/main/examples/text_agents/mcp_plugins):
  a text agent that reads the team's issues in Sentry, GitHub and Linear, the customer in
  HubSpot and Salesforce, and your own calendar, Drive, Docs, Calendly, Cal.com and Slack.

## What else is in the box

- **Agents as code.** Keep the agent's config, instructions, skills, knowledge and simulations in
  a directory next to your code. Review changes in pull requests, and ship them with
  `sync_agent`. See
  [Creating an agent](https://getstream.io/agents/docs/creating-an-agent/?server=python).
- **Dispatch workers.** Register a tool once on a worker on your own servers. Every agent whose
  tool group contains the tool can call it, also in the sessions that web and mobile apps open.
  The worker connects out to Stream, so you open no ports. See
  [Tool calling and dispatch](https://getstream.io/agents/docs/tool-calling-and-dispatch/?server=python).
- **Conversation history.** Users come back to their conversations: list, search and resume
  them. Fork a conversation to try it again with a different model or agent. See
  [Session history and forking](https://getstream.io/agents/docs/session-history-and-forking/?server=python).
- **Telephony.** Buy a phone number from code, let the agent answer and make calls, and transfer
  a call to a person. See [Telephony](https://getstream.io/agents/docs/telephony/?server=python).
- **Model routing.** One API for LLMs, speech to text, text to speech and speech to speech. A
  route tries its preferred model first and fails over to the next one when it is down. Change
  the model in the config, not in the code. See
  [Routers](https://getstream.io/agents/docs/router-intro/?server=python).
- **Spend limits.** Cap what the organization, an app, an API key, a user or a team can spend in
  a day, a week or a month. Sign a team into a user's token, and the work of that user counts
  against the limits of the team. See
  [Spend limits](https://getstream.io/agents/docs/spend-limits/?server=python).
- **Per-user connections.** Let each user connect their own Linear account from your app: your
  backend starts the sign-in, and the agent then acts as that user. Connect the company's
  account once for all users. See
  [User connection](https://getstream.io/agents/docs/connectors/user-connection/?server=python).

## Development

See [DEVELOPMENT.md](https://github.com/GetStream/stream-agents-python/blob/main/DEVELOPMENT.md)
to set up the workspace, run the tests and make a release.

## License

Apache 2.0. See [LICENSE](https://github.com/GetStream/stream-agents-python/blob/main/LICENSE).
