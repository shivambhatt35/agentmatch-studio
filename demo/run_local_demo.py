"""Run all five agents in one process and watch them talk to each other (no network needed).

    python demo/run_local_demo.py            # prints the trace and writes docs/agent-transcript.txt
The 'you' agent plays the human on ASI:One: it sends one chat message and prints the final report.
"""
import asyncio
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["AGENT_MAILBOX"] = "0"
for k in ("MATCHER", "PLANNER", "TEA", "SHOWRUNNER"):
    os.environ[f"{k}_SEED"] = f"agentmatch-studio local demo seed {k.lower()}"  # demo-only seeds, never reuse for real agents

from uagents import Agent, Bureau, Context, Protocol
from uagents_core.contrib.protocols.chat import ChatAcknowledgement, ChatMessage, TextContent, chat_protocol_spec

from agents import matcher, orchestrator, planner, tea
from agents.common import now, reply, text_of
from uuid import uuid4

REQUEST = """goal: build a research assistant with APIs and a polished UI, then pitch it with a voice demo
Nova: research, summarization, ai
Byte: api, coding, python
Pixel: design, ui, product
Echo: storytelling, writing, voice
Mint: planning, workflow, team"""

log = []
def trace(line):
    log.append(line); print(line, flush=True)

showrunner = orchestrator.build(matcher.agent.address, planner.agent.address, tea.agent.address, trace)
you = Agent(name="you", seed="agentmatch-studio demo user", port=8010, mailbox=False)
proto = Protocol(spec=chat_protocol_spec)
done = asyncio.Event()
final = {}

@you.on_event("startup")
async def go(ctx: Context):
    await asyncio.sleep(2)
    await ctx.send(showrunner.address, ChatMessage(timestamp=now(), msg_id=uuid4(), content=[TextContent(type="text", text=REQUEST)]))

@proto.on_message(ChatMessage)
async def got(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(timestamp=now(), acknowledged_msg_id=msg.msg_id))
    final["text"] = text_of(msg); done.set()

@proto.on_message(ChatAcknowledgement)
async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement): pass
you.include(proto)

async def main():
    bureau = Bureau(port=8099, endpoint="http://127.0.0.1:8099/submit")
    for a in (matcher.agent, planner.agent, tea.agent, showrunner, you):
        bureau.add(a)
    task = asyncio.create_task(bureau.run_async())
    try:
        await asyncio.wait_for(done.wait(), 60)
    finally:
        task.cancel()
    out = ["REQUEST (what the user types into ASI:One)", "-" * 44, REQUEST, "", "AGENT TRACE (real messages between agents)", "-" * 44, *log,
           "", "FINAL REPORT (what the user reads back)", "-" * 44, final["text"]]
    (ROOT / "docs" / "agent-transcript.txt").write_text("\n".join(out) + "\n")
    print("\n" + final["text"])

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (asyncio.TimeoutError, asyncio.CancelledError):
        sys.exit("pipeline did not finish")
