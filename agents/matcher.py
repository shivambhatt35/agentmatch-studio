"""AgentMatch: rank agent profiles for a goal. Text in -> readable ranking; JSON in -> JSON out."""
import json

from agents.common import make_agent
from core.matching import parse_team_text, rank

DESCRIPTION = ("AgentMatch ranks agent profiles for your project using transparent keyword + synonym "
               "matching. Send a goal and a list of agents (name: skills) and get a ranked shortlist "
               "with the reason for every score. Part of AgentMatch Studio: Match, Plan, Spill.")
HELP = ('Send a goal and the agents to compare, for example:\n'
        'goal: build a research assistant with APIs\nNova: research, summarization, ai\n'
        'Byte: api, coding\nPixel: design, ui\n'
        'or JSON: {"goal": "...", "profiles": [{"name": "Nova", "skills": ["research"]}]}')


def answer_for(text):
    wants_json = text.lstrip().startswith("{")
    try:
        goal, profiles = parse_team_text(text)
    except ValueError:
        return HELP
    ranked = rank(goal, profiles)
    if wants_json:
        out = {"goal": goal, "matches": ranked, "method": "keyword + synonym concepts; addresses and availability not verified"}
        try:
            ref = json.loads(text).get("ref")
            if ref is not None:
                out["ref"] = ref  # lets the orchestrator correlate replies
        except (ValueError, AttributeError):
            pass
        return json.dumps(out)
    lines = [f"Ranking for: {goal}", ""]
    lines += [f"{i}. {m['name']} - {m['score']}/100 - {m['why']}" for i, m in enumerate(ranked, 1)]
    return "\n".join(lines + ["", "Scores are a keyword heuristic, not a verified capability test."])


agent = make_agent("agentmatch", "MATCHER", 8000, DESCRIPTION, answer_for)
if __name__ == "__main__":
    agent.run()
