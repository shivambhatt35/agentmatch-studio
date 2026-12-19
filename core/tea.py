"""Spill the Tea, pipeline edition: turn a team plan into a single-narrator gossip story.

Deterministic and grounded: every sentence is built from the goal, the plan and the
purchases that were passed in. Nothing is invented. dist/web mirrors this in JavaScript
(tests/test_web.py checks both produce identical text).
For stories about external sources (GitHub, arXiv, Agentverse links or pasted text) see
core/spill_engine.py, vendored from the original Spill the Tea agent.
"""


def join_list(items):
    items = [str(i) for i in items]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def story_from_plan(goal, plan, members=None, buys=None):
    """plan: output of core.matching.plan_team. members: profiles. buys: [{name, creator}]."""
    names = [str(m.get("name", "Unnamed")) for m in (members or [])] or sorted(plan.get("workload", {}))
    steps, gaps = plan.get("steps", []), plan.get("gaps", [])
    paras = [f"You know who I met today? A whole crew, and they are planning this: {goal}."]
    paras.append(f"Here's the cast: {join_list(names)}." if names else "Nobody has joined the cast yet.")
    if not steps and not gaps:
        paras.append("I couldn't spot any capability words in that goal, so there's no plan to gossip about yet.")
    for s in steps:
        line = f"For {s['need']}, {s['owner']} has it covered"
        line += f", and {s['backup']} is hovering nearby just in case." if s.get("backup") else "."
        paras.append(line)
    if gaps:
        paras.append(f"Now the plot thickens. Nobody on this team owns {join_list(gaps)}. That's a hole in the story.")
    elif steps:
        paras.append("And get this: every single step has an owner. Suspiciously organized.")
    if buys:
        paras.append("Plot twist: the crew went shopping on the marketplace shelf and picked up "
                     + join_list([f"{b['name']} by {b['creator']}" for b in buys]) + ".")
    paras.append("And THAT is the tea. Everything here comes from your plan. Scores are keyword heuristics, not verified results.")
    return "\n\n".join(paras)


def goss_meter(plan, buys=None):
    """Fun, transparent 'how juicy is this plan' score from 0 to 100. Not a quality measure.

    cast: +5 per member (max 6) | gap: +15 each ("the plot thickens") |
    backup: +8 per step with a backup ("waiting in the wings") | shelf purchase: +12 each ("plot twist")
    """
    cast = len(plan.get("workload", {}))
    if cast == 0:
        return {"score": 0, "label": "No tea yet", "parts": []}
    gaps = len(plan.get("gaps", []))
    backups = sum(1 for s in plan.get("steps", []) if s.get("backup"))
    twists = len(buys or [])
    parts = [("cast of %d" % cast, 5 * min(cast, 6)), ("%d gap%s" % (gaps, "" if gaps == 1 else "s"), 15 * gaps),
             ("%d backup%s" % (backups, "" if backups == 1 else "s"), 8 * backups),
             ("%d plot twist%s" % (twists, "" if twists == 1 else "s"), 12 * twists)]
    score = min(100, 10 + sum(p for _, p in parts))
    label = "Lukewarm tea" if score < 25 else "Steeping" if score < 50 else "Piping hot" if score < 75 else "Scalding"
    return {"score": score, "label": label, "parts": [[t, pts] for t, pts in parts]}
