"""TeamPlanner: turn a shortlist into an owner-per-step hand-off plan."""
import json

from agents.common import make_agent
from core.matching import parse_team_text, plan_team

DESCRIPTION = ("TeamPlanner takes your goal and your shortlisted agents and returns a hand-off plan: one owner "
               "per step, a backup, and the capability gaps left to fill. Part of AgentMatch Studio: Match, Plan, Spill.")
HELP = ('Tell me the goal and your team, for example:\ngoal: build a research assistant with APIs\n'
        'Nova: research, summarization, ai\nByte: api, coding\nOr paste the JSON exported by AgentMatch Studio.')


def answer_for(text):
    wants_json = text.lstrip().startswith("{")
    try:
        goal, members = parse_team_text(text)
    except ValueError:
        return HELP
    plan = plan_team(goal, members)
    if wants_json:
        try:
            ref = json.loads(text).get("ref")
            if ref is not None:
                plan["ref"] = ref
        except (ValueError, AttributeError):
            pass
        return json.dumps(plan)
    if not plan["steps"] and not plan["gaps"]:
        return "I couldn't find any capability words in that goal. Try e.g. 'research', 'api', 'design'."
    lines = [f"Plan for: {goal}", ""]
    for s in plan["steps"]:
        lines.append(f"{s['step']}. {s['need']} -> {s['owner']}" + (f" (backup: {s['backup']})" if s["backup"] else ""))
    lines += [f"-  {g} -> nobody yet (gap)" for g in plan["gaps"]]
    return "\n".join(lines + ["", plan["tip"]])


agent = make_agent("teamplanner", "PLANNER", 8001, DESCRIPTION, answer_for)
if __name__ == "__main__":
    agent.run()
