"""Shared scaffolding so every agent speaks the Fetch.ai Agent Chat Protocol the same way."""
import asyncio
import os
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, EndSessionContent, TextContent, chat_protocol_spec)


def now():
    return datetime.now(timezone.utc)


def text_of(msg):
    return "".join(c.text for c in msg.content if isinstance(c, TextContent)).strip()


def reply(text):
    return ChatMessage(timestamp=now(), msg_id=uuid4(),
                       content=[TextContent(type="text", text=text), EndSessionContent(type="end-session")])


def make_agent(name, env_prefix, default_port, description, answer_for):
    """Build an agent whose chat handler returns answer_for(text).

    Env: <PREFIX>_SEED (keep it secret, gives the agent a stable agent1... address),
         <PREFIX>_PORT, AGENT_MAILBOX=0 to disable the Agentverse mailbox for local runs.
    """
    agent = Agent(
        name=name,
        seed=os.getenv(f"{env_prefix}_SEED") or None,
        port=int(os.getenv(f"{env_prefix}_PORT", default_port)),
        mailbox=os.getenv("AGENT_MAILBOX", "1") == "1",
        description=description,
        publish_agent_details=True,
    )
    protocol = Protocol(spec=chat_protocol_spec)

    @protocol.on_message(ChatMessage)
    async def handle(ctx: Context, sender: str, msg: ChatMessage):
        await ctx.send(sender, ChatAcknowledgement(timestamp=now(), acknowledged_msg_id=msg.msg_id))
        text = text_of(msg)
        if not text:
            return
        try:
            out = await asyncio.to_thread(answer_for, text)
        except Exception as exc:  # never crash the agent on bad input
            ctx.logger.warning("answer_for failed: %s", exc)
            out = "Sorry, I couldn't process that. Send a goal and your agents, e.g. 'goal: ...' then 'Name: skill, skill'."
        await ctx.send(sender, reply(out))

    @protocol.on_message(ChatAcknowledgement)
    async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        pass

    agent.include(protocol, publish_manifest=True)
    return agent
