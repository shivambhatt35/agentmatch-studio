"""Showrunner: one chat message in, the whole Match -> Plan -> Spill pipeline out.

It talks to the three worker agents over the Agent Chat Protocol (agent-to-agent):
  user -> Showrunner -> AgentMatch (rank) -> TeamPlanner (plan) -> Spill the Tea (story) -> user
Replies are correlated with a `ref` id carried in the JSON, so many users can be served at once.
Env: MATCHER_ADDRESS, PLANNER_ADDRESS, TEA_ADDRESS (the agent1... addresses of the workers).
"""
import json
import os
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import ChatAcknowledgement, ChatMessage, TextContent, chat_protocol_spec

from agents.common import now, reply, text_of
from core.matching import parse_team_text
from core.tea import goss_meter

DESCRIPTION = ("Showrunner runs the whole AgentMatch Studio pipeline in one message: it asks AgentMatch to rank "
               "your agents, TeamPlanner to assign every step, and Spill the Tea to narrate the plan. "
               "Send 'goal: ...' then 'Name: skill, skill' lines.")
HELP = ('Send a goal and the agents to consider, e.g.\ngoal: build a research assistant with APIs and a UI\n'
        'Nova: research, summarization, ai\nByte: api, coding\nPixel: design, ui')
MAX_TEAM = 4


def chat(payload):
    return ChatMessage(timestamp=now(), msg_id=uuid4(), content=[TextContent(type="text", text=json.dumps(payload))])


def final_report(st):
    lines = [f"Showrunner report", f"Goal: {st['goal']}", "", "1. MATCH (AgentMatch)"]
    lines += [f"   {i}. {m['name']} - {m['score']}/100" for i, m in enumerate(st["ranking"], 1)]
    lines += ["", f"   Shortlisted: {', '.join(m['name'] for m in st['members'])}", "", "2. PLAN (TeamPlanner)"]
    lines += [f"   {s['step']}. {s['need']} -> {s['owner']}" + (f" (backup {s['backup']})" if s["backup"] else "") for s in st["plan"]["steps"]]
    lines += [f"   -  {g} -> nobody yet (gap)" for g in st["plan"]["gaps"]]
    gm = goss_meter(st["plan"], [m for m in st["members"] if m.get("creator")])
    lines += ["", f"   Goss meter: {gm['score']}/100 ({gm['label']})", "", "3. SPILL (Spill the Tea)", "", st["story"]]
    return "\n".join(lines)


def build(matcher, planner, tea, trace=lambda s: None):
    agent = Agent(name="showrunner", seed=os.getenv("SHOWRUNNER_SEED") or None,
                  port=int(os.getenv("SHOWRUNNER_PORT", "8003")), mailbox=os.getenv("AGENT_MAILBOX", "1") == "1",
                  description=DESCRIPTION, publish_agent_details=True)
    protocol = Protocol(spec=chat_protocol_spec)
    pending = {}
    workers = {matcher: "agentmatch", planner: "teamplanner", tea: "spillthetea"}

    @protocol.on_message(ChatMessage)
    async def handle(ctx: Context, sender: str, msg: ChatMessage):
        await ctx.send(sender, ChatAcknowledgement(timestamp=now(), acknowledged_msg_id=msg.msg_id))
        text = text_of(msg)
        if not text:
            return
        if sender in workers:
            await on_worker(ctx, sender, text)
            return
        try:
            goal, profiles = parse_team_text(text)
        except ValueError:
            await ctx.send(sender, reply(HELP))
            return
        ref = uuid4().hex[:8]
        pending[ref] = {"user": sender, "goal": goal, "profiles": profiles}
        trace(f"you -> showrunner: goal={goal!r}, {len(profiles)} candidate agents")
        trace(f"showrunner -> agentmatch: rank {len(profiles)} profiles")
        await ctx.send(matcher, chat({"goal": goal, "profiles": profiles, "ref": ref}))

    async def on_worker(ctx, sender, text):
        try:
            data = json.loads(text)
        except ValueError:
            return
        st = pending.get(data.get("ref"))
        if not st:
            return
        who = workers[sender]
        if who == "agentmatch":
            st["ranking"] = data["matches"]
            picks = [m for m in data["matches"] if m["score"] > 20][:MAX_TEAM] or data["matches"][:3]
            by_name = {str(p.get("name", "Unnamed")): p for p in st["profiles"]}
            st["members"] = [by_name[m["name"]] for m in picks if m["name"] in by_name]
            trace(f"agentmatch -> showrunner: top {data['matches'][0]['name']} ({data['matches'][0]['score']}/100); shortlisting {len(st['members'])}")
            trace("showrunner -> teamplanner: assign owners")
            await ctx.send(planner, chat({"goal": st["goal"], "members": st["members"], "ref": data["ref"]}))
        elif who == "teamplanner":
            st["plan"] = data
            trace(f"teamplanner -> showrunner: {len(data['steps'])} steps, gaps={data['gaps'] or 'none'}")
            trace("showrunner -> spillthetea: narrate the plan")
            buys = [{"name": m["name"], "creator": m["creator"]} for m in st["members"] if m.get("creator")]
            await ctx.send(tea, chat({"goal": st["goal"], "members": st["members"], "buys": buys, "ref": data["ref"]}))
        else:
            st["story"] = data["story"]
            trace("spillthetea -> showrunner: story ready")
            trace("showrunner -> you: final report")
            del pending[data["ref"]]
            await ctx.send(st["user"], reply(final_report(st)))

    @protocol.on_message(ChatAcknowledgement)
    async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        pass

    agent.include(protocol, publish_manifest=True)
    return agent


if __name__ == "__main__":
    build(os.environ["MATCHER_ADDRESS"], os.environ["PLANNER_ADDRESS"], os.environ["TEA_ADDRESS"]).run()
