"""AgentMatch (hosted on Agentverse): ranks agent profiles for a goal with transparent keyword + synonym matching.
Part of Spilled / AgentMatch Studio. https://github.com/shivambhatt35/agentmatch-studio
Send: 'goal: ...' then lines 'Name: skill, skill'   (or JSON {"goal": "...", "profiles": [...]})"""
import asyncio, json, re
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, EndSessionContent, TextContent, chat_protocol_spec)

# ---------------- matching engine (same code as core/matching.py) ----------------
"""Shared matching + planning logic for AgentMatch and TeamPlanner.

Pure functions, no network and no API keys. The browser demo (dist/index.html)
implements the same algorithm in JavaScript so both give the same scores.

Method: keyword + synonym concepts. Free text is normalised to lowercase
word tokens (a trailing plural "s" is dropped), then looked up against a small
concept table. This is a transparent heuristic, not semantic understanding.
"""
import re

# concept -> terms that signal it (matched as whole words / whole phrases)
CONCEPTS = {
    "research": ["research", "researcher", "analysis", "analyze", "analyse", "investigate",
                 "literature", "paper", "insight", "sources", "fact check"],
    "summarization": ["summarize", "summarise", "summary", "summarization", "brief", "digest", "tldr"],
    "ai": ["ai", "llm", "ml", "gpt", "nlp", "machine learning", "language model", "genai"],
    "api": ["api", "integration", "integrate", "sdk", "backend", "webhook", "endpoint", "mcp"],
    "coding": ["code", "coding", "engineering", "engineer", "python", "javascript", "typescript",
               "developer", "software", "programming", "script"],
    "data": ["data", "dataset", "analytics", "statistic", "database", "sql", "metric", "forecasting",
             "forecast", "pattern"],
    "design": ["design", "ui", "ux", "frontend", "interface", "visual", "brand", "mockup"],
    "product": ["product", "roadmap", "mvp", "startup", "strategy", "market fit"],
    "planning": ["plan", "planning", "project", "workflow", "coordination", "coordinate", "schedule",
                 "operation", "organize", "team", "manage"],
    "writing": ["write", "writing", "content", "copy", "documentation", "docs", "blog", "article", "email"],
    "storytelling": ["story", "storytelling", "narrative", "pitch", "demo", "presentation", "slide",
                     "deck", "communication", "speech"],
    "voice": ["voice", "audio", "speech", "podcast", "tts", "narration", "sound"],
    "finance": ["finance", "financial", "trading", "trade", "stock", "invest", "investing", "crypto",
                "risk", "portfolio", "usdc"],
    "security": ["security", "audit", "compliance", "privacy", "safety", "vulnerability"],
    "testing": ["test", "testing", "qa", "quality", "evaluation", "evaluate", "review", "feedback",
                "critique"],
}

# Order concepts usually matter in a hand-off pipeline (used by the planner).
PIPELINE = ["research", "data", "summarization", "ai", "api", "coding", "security", "testing",
            "planning", "product", "design", "writing", "storytelling", "voice", "finance"]


def _norm_token(t):
    return t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") else t


def normalize(text):
    """' research assistant api ' style string: lowercase word tokens, plural s dropped."""
    tokens = re.findall(r"[a-z0-9]+", str(text).lower())
    return " " + " ".join(_norm_token(t) for t in tokens) + " "


_TERM_TO_CONCEPT = [(c, " " + normalize(t).strip() + " ") for c, terms in CONCEPTS.items() for t in terms]


def concepts_in(text):
    """Set of concepts whose terms appear in text."""
    n = normalize(text)
    return {c for c, term in _TERM_TO_CONCEPT if term in n}


def score_profile(goal, profile):
    """Score one profile against a goal.

    Skills count fully (1.0); words only in role/bio count 0.4.
    Returns dict(score, matched, via_skills, via_text, needs).
    """
    needs = sorted(concepts_in(goal))
    skills = [str(s).strip() for s in (profile.get("skills") or []) if str(s).strip()]
    skill_c = concepts_in(" . ".join(skills))
    text_c = concepts_in(" . ".join(str(profile.get(k, "")) for k in ("role", "bio", "text")))
    via_skills = [c for c in needs if c in skill_c]
    via_text = [c for c in needs if c in text_c and c not in skill_c]
    weight = len(via_skills) + 0.4 * len(via_text)
    denom = max(1, min(len(needs), 3))
    score = min(100, round(20 + 80 * weight / denom)) if needs else 20
    return {"score": score, "matched": via_skills + via_text, "via_skills": via_skills,
            "via_text": via_text, "needs": needs}


def rank(goal, profiles, limit=100):
    """Rank profiles for a goal. Output keeps the original profile fields."""
    out = []
    for p in list(profiles)[:limit]:
        if not isinstance(p, dict):
            continue
        s = score_profile(goal, p)
        out.append({
            "name": str(p.get("name", "Unnamed")),
            "address": p.get("address"),
            "skills": [str(x) for x in (p.get("skills") or [])],
            "score": s["score"],
            "matching_concepts": s["matched"],
            "why": explain(s),
        })
    return sorted(out, key=lambda x: -x["score"])


def explain(s):
    if not s["needs"]:
        return "No recognised capability words in the goal, so every profile gets the base score."
    if not s["matched"]:
        return "No overlap with: " + ", ".join(s["needs"]) + "."
    bits = []
    if s["via_skills"]:
        bits.append("skills cover " + ", ".join(s["via_skills"]))
    if s["via_text"]:
        bits.append("profile text mentions " + ", ".join(s["via_text"]))
    return "; ".join(bits) + "."


def coverage(goal, members):
    """Which goal needs does a team cover? members: profiles with skills."""
    needs = sorted(concepts_in(goal))
    covered = set()
    for m in members:
        covered |= concepts_in(" . ".join(str(s) for s in (m.get("skills") or [])))
    return {"needs": needs, "covered": [c for c in needs if c in covered],
            "gaps": [c for c in needs if c not in covered]}


def plan_team(goal, members):
    """Assign each goal need to the best member and order the hand-offs.

    Deterministic: the owner of a need is the member whose skills hit it, preferring
    the member with the fewest tasks so far (spreads load), then name order.
    """
    members = [m for m in members if isinstance(m, dict)]
    needs = coverage(goal, members)
    order = {c: i for i, c in enumerate(PIPELINE)}
    todo = sorted(needs["needs"], key=lambda c: order.get(c, 99))
    load = {str(m.get("name", "Unnamed")): [] for m in members}
    skill_sets = {str(m.get("name", "Unnamed")): concepts_in(" . ".join(str(s) for s in (m.get("skills") or [])))
                  for m in members}
    steps, unowned = [], []
    for c in todo:
        owners = sorted((n for n, cs in skill_sets.items() if c in cs), key=lambda n: (len(load[n]), n))
        if not owners:
            unowned.append(c)
            continue
        load[owners[0]].append(c)
        steps.append({"step": len(steps) + 1, "need": c, "owner": owners[0],
                      "backup": owners[1] if len(owners) > 1 else None})
    return {"goal": goal, "steps": steps, "workload": load, "gaps": unowned,
            "tip": ("Fill the gaps (" + ", ".join(unowned) + ") with another agent before you start."
                    if unowned else "Every need has an owner. Pass each step's output to the next owner.")}


def parse_team_text(text):
    """Lenient parser for chat input. Accepts JSON or lines like
         goal: build a research assistant
         Nova: research, ai
    Returns (goal, [ {name, skills} ]) or raises ValueError."""
    import json
    text = str(text).strip()
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            members = data.get("members") or data.get("profiles") or data.get("team")
            if isinstance(members, list):
                return str(data.get("goal", "")), members
    except ValueError:
        pass
    goal, members = "", []
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, _, rest = line.partition(":")
        key, rest = key.strip(), rest.strip()
        if not key or not rest:
            continue
        if key.lower() in ("goal", "project", "task"):
            goal = rest
        else:
            members.append({"name": key, "skills": [s.strip() for s in rest.split(",") if s.strip()]})
    if not goal or not members:
        raise ValueError("need a goal and at least one member")
    return goal, members


# ---------------- the agent ----------------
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



agent = Agent()
protocol = Protocol(spec=chat_protocol_spec)


def _now():
    return datetime.now(timezone.utc)


@protocol.on_message(ChatMessage)
async def handle(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(timestamp=_now(), acknowledged_msg_id=msg.msg_id))
    text = "".join(c.text for c in msg.content if isinstance(c, TextContent)).strip()
    if not text:
        return
    try:
        out = answer_for(text)
    except Exception as exc:
        ctx.logger.warning("answer_for failed: %s", exc)
        out = HELP
    await ctx.send(sender, ChatMessage(timestamp=_now(), msg_id=uuid4(),
                   content=[TextContent(type="text", text=out), EndSessionContent(type="end-session")]))


@protocol.on_message(ChatAcknowledgement)
async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


agent.include(protocol, publish_manifest=True)
