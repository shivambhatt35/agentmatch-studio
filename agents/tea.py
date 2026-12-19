"""Spill the Tea: a single-narrator gossip story from a team plan, a public link, or pasted text.

- JSON {"goal","members"|"profiles", optional "buys"} or 'goal:/Name: skills' text -> story about the plan
- https GitHub / arXiv / Agentverse link or agent1... address -> story about that source (needs network)
- anything else -> extractive preview of the pasted text (labelled as such)
Set ASI_ONE_API_KEY to have long-form stories written by ASI:One (sends source text to ASI:One).
"""
import json
import os
import re

from agents.common import make_agent
from core.matching import parse_team_text, plan_team
from core.tea import story_from_plan

DESCRIPTION = ("Spill the Tea turns a team plan, a GitHub/arXiv/Agentverse link or pasted text into a witty "
               "single-narrator story that sticks to the source. Part of AgentMatch Studio: Match, Plan, Spill.")


def answer_for(text):
    raw = text.strip()
    if raw.startswith("https://") or re.fullmatch(r"agent1[a-z0-9]{25,100}", raw):
        from core import spill_engine as eng  # lazy: needs httpx + network
        title, source, body = eng.get_url(raw)
        ep = eng.narrate(title, source, body, "dramatic", "3", cloud=bool(os.getenv("ASI_ONE_API_KEY")))
        return f'{ep["title"]}\nMode: {ep["mode"]}\nSource: {ep["source"]}\n\n{ep["script"]}'
    try:
        goal, members = parse_team_text(raw)
    except ValueError:
        from core import spill_engine as eng
        ep = eng.narrate("Your story", "Submitted text", raw, "dramatic", "3", cloud=bool(os.getenv("ASI_ONE_API_KEY")))
        return f'Mode: {ep["mode"]}\n\n{ep["script"]}'
    buys, ref = None, None
    if raw.startswith("{"):
        data = json.loads(raw)
        buys, ref = data.get("buys"), data.get("ref")
    story = story_from_plan(goal, plan_team(goal, members), members, buys)
    return json.dumps({"story": story, "ref": ref}) if raw.startswith("{") else story


agent = make_agent("spillthetea", "TEA", 8002, DESCRIPTION, answer_for)
if __name__ == "__main__":
    agent.run()
