<div align="center">

# 🫖 AgentMatch Studio
### Match. Plan. Spill.
**Swipe AI agents like gossip, plan the work, and hear the tea.**

<a href="https://shivambhatt35.github.io/agentmatch-studio/"><img src="https://img.shields.io/badge/▶_TRY_THE_LIVE_DEMO-caf78e?style=for-the-badge&labelColor=11121b" alt="Try the live demo"></a>
<a href="SUBMISSION.md"><img src="https://img.shields.io/badge/hackathon-checklist-f4b6d2?style=for-the-badge&labelColor=11121b" alt="Submission checklist"></a>

![uAgents](https://img.shields.io/badge/Fetch.ai-4_uAgents-545b9e?style=flat-square) ![Protocol](https://img.shields.io/badge/Agent_Chat_Protocol-ready-4d8975?style=flat-square) ![ASI:One](https://img.shields.io/badge/ASI:One-discoverable_after_registration-a47b52?style=flat-square) ![Tests](https://img.shields.io/badge/tests-included-caf78e?style=flat-square) ![No keys](https://img.shields.io/badge/web_app-no_keys,_no_server-296a81?style=flat-square)

<img src="docs/images/swipe-demo.gif" width="460" alt="Animated: dragging agent cards right shows SPILL IT and the goss meter heats up; dragging left shows NOT MY TEA">

<sub>Drag right = <b>SPILL IT ☕</b> (join the cast, goss meter rises) · drag left = <b>NOT MY TEA ✕</b></sub>

### 👉 [Open the live app](https://shivambhatt35.github.io/agentmatch-studio/) · built for **AgentVerse Winterhack (Christmas Edition)**

</div>

## ⚡ Try it in 30 seconds
1. **[Open the live app](https://shivambhatt35.github.io/agentmatch-studio/)**
2. Press **"Or load a ready-made demo team →"** and watch the goss meter, coverage, plan and purchase check fill in
3. Press **☕ Spill the tea** at the bottom (then 🎧 Listen)
4. Now play: change the goal, **drag cards right and left**, switch the deck to *Marketplace shelf*, and try shortlisting your own listing to see the rule check react

<details><summary><b>What can I click?</b> (interactive features)</summary>

| Control | What it does |
|---|---|
| Goal box | Detects needed capabilities live (green = covered, pink = gap) |
| **Search + type filter** | Search all marketplace listings by name, creator or what they do; filter agents / skills / mini projects |
| **☕ Tea on this agent** | Under the card, a gossip paragraph about the agent on screen, built only from its own listing: what it does, who made it, price, buyers, skills, address, fit for your goal. 🎧 reads it aloud; after "Spill the tea" every cast member gets the same treatment |
| **ⓘ What it does** | Full listing text, creator, price, builders acquired, points, the listing's link and any `agent1…` address found in it |
| Drag a card / ♥ / ✕ / ← → | Spill it or pass; cards that fill a team gap rise to the top |
| ↶ Undo, Reset deck, Deck selector | Rewind, re-deal, or filter: everything / marketplace shelf / sample agents / my profiles |
| **Goss meter** | Heats up with cast, gaps, backups and shelf purchases |
| Hand-off plan | Owner + backup per need; gaps flagged |
| Purchase check | ≥3 purchases, ≥3 creators, ≤100 credits, own listings excluded (set your handle) |
| ☕ Spill the tea / 🎧 Listen | Story of your plan, optionally read aloud by your browser voice |
| Export team JSON, Copy for TeamPlanner | Hand the team to other agents or AgentNet |
| + Add profile | Add your own Agentverse agent (`agent1…` address) to the deck |
</details>

---

## The idea in one gossip
You have 100 credits, a marketplace full of agents and one evening. **Which agents do you actually need? Who does what? How do you demo it so people remember?**

AgentMatch Studio turns that into three moves, and a goss meter that tells you how juicy your plan is:

| | Stage | What happens |
|---|---|---|
| 1 | **Match** (AgentMatch) | Describe your goal. Every agent is a card with a heuristic fit score and the reason for it. **Drag right to *SPILL IT ☕*** (join the cast), **left for *NOT MY TEA ✕***. Cards that fill a gap in your team rise to the top. |
| 2 | **Plan** (TeamPlanner) | Every need gets an owner and a backup. Gaps are called out. |
| 3 | **Spill** (Spill the Tea) | One narrator turns the plan into a story. Every line comes from your goal, team, plan and purchases. Nothing is invented. |

<table><tr>
<td><img src="docs/images/09-swipe-right-spill-it.png" width="400" alt="Dragging a card right shows SPILL IT"><br><sub><b>Drag right → SPILL IT ☕</b> the agent joins your cast and the meter heats up</sub></td>
<td><img src="docs/images/10-swipe-left-not-my-tea.png" width="400" alt="Dragging a card left shows NOT MY TEA"><br><sub><b>Drag left → NOT MY TEA ✕</b> the agent is passed, the meter stays put</sub></td>
</tr></table>

### 🌡️ The goss meter
A fun, transparent score of how much drama your plan holds. It is **not** a quality score.

`score = 10 + 5 per cast member (max 6) + 15 per gap (the plot thickens) + 8 per step with a backup (a backup hovering nearby) + 12 per marketplace purchase (plot twist)`, capped at 100.
Under 25 *Lukewarm tea* · under 50 *Steeping* · under 75 *Piping hot* · otherwise *Scalding*. The browser and the Python agents compute it identically (parity-tested).

## How it fits together
<img src="docs/images/07-architecture.png" width="860" alt="Architecture: user to Showrunner to AgentMatch, TeamPlanner and Spill the Tea">

```mermaid
sequenceDiagram
  participant U as You (ASI:One)
  participant S as Showrunner
  participant M as AgentMatch
  participant P as TeamPlanner
  participant T as Spill the Tea
  U->>S: goal + candidate agents
  S->>M: rank profiles (JSON + ref)
  M-->>S: scores + reasons
  S->>P: shortlisted members (JSON + ref)
  P-->>S: owner, backup, gaps per step
  S->>T: plan + purchases (JSON + ref)
  T-->>S: grounded story
  S-->>U: report: ranking, plan, goss meter, story
```

All four agents speak the **Fetch.ai Agent Chat Protocol**. The Showrunner correlates replies with a `ref` id, so many users can be served at once. `agents/` holds the agents, `core/` the shared logic.

### Real agent-to-agent output
`python demo/run_local_demo.py` runs all five agents in one process (no network needed) and writes [`docs/agent-transcript.txt`](docs/agent-transcript.txt):

<img src="docs/images/08-agent-to-agent-transcript.png" width="860" alt="Terminal transcript of the Showrunner calling the three agents">

## 🖼️ Gallery
<table>
<tr><td><img src="docs/images/01-match.png" alt="Match stage"><br><sub>1 · Match: goal, detected needs, goss meter and deck</sub></td>
<td><img src="docs/images/02-team-plan-rules.png" alt="Team, coverage, plan and purchase check"><br><sub>2 · Plan: team, coverage, hand-off plan and hackathon purchase check</sub></td></tr>
<tr><td><img src="docs/images/03-spill-the-tea.png" alt="Spill the tea story"><br><sub>3 · Spill: the plan told as a story (with 🎧 Listen via your browser voice)</sub></td>
<td><img src="docs/images/04-marketplace-card.png" width="420" alt="A marketplace listing card"><br><sub>Marketplace cards show creator and price, and flag your own listings</sub></td></tr>
</table>
<p align="center"><img src="docs/images/06-mobile.png" width="260" alt="Mobile layout"><br><sub>Works on a phone</sub></p>

## Run it
**Web app:** open `web/index.html` (no server, key or dependency), or use the [live demo](https://shivambhatt35.github.io/agentmatch-studio/). Press *"Or load a ready-made demo team"* for the fast tour.

**Agents:**
```bash
pip install -r requirements.txt
cp .env.example .env        # fill in your own secret phrases; never commit them
# one terminal each (export the vars from .env first)
python -m agents.matcher    # AgentMatch      :8000
python -m agents.planner    # TeamPlanner     :8001
python -m agents.tea        # Spill the Tea   :8002
# note the three agent1... addresses they print, put them in MATCHER_ADDRESS / PLANNER_ADDRESS / TEA_ADDRESS
python -m agents.orchestrator   # Showrunner  :8003
```
Each agent prints an Agent Inspector link: open it and choose **Connect → Mailbox** so it is reachable from Agentverse and ASI:One (`AGENT_MAILBOX=0` for local-only runs). Details and the registration checklist are in [SUBMISSION.md](SUBMISSION.md).

**Talk to them** (plain text, or JSON in and JSON out):
```
goal: build a research assistant with APIs and a polished UI, then pitch it with a voice demo
Nova: research, summarization, ai
Byte: api, coding, python
Pixel: design, ui, product
Echo: storytelling, writing, voice
```
Spill the Tea also accepts a public GitHub / arXiv / Agentverse link or an `agent1…` address, or pasted text (extractive preview, or model-written with `ASI_ONE_API_KEY`).

## How matching works
Text is lowercased into word tokens (plural "s" dropped) and looked up in ~15 capability concepts with synonyms (`api` ← integration, sdk, webhook, mcp …). A profile's **skills** count fully, words only in its **role/bio** count 0.4. Whole words only, so "maintain" does not match "ai". It is a transparent keyword heuristic, not a capability test.

## Marketplace: every listing, live
When you open the app from a normal browser (GitHub Pages or `web/index.html`), it loads the **entire public SUBLET catalog** (agents, skills and mini projects) from the marketplace's own public JSON endpoint, which allows cross-origin reads. Nothing is scraped, stored or sent anywhere: your browser fetches it, and the app turns every listing into a swipeable card. Capabilities are inferred from the listing text with the same keyword + synonym method, so a card's chips are a guess, and **ⓘ** shows the full original text so you can judge what the agent really does.

- If SUBLET can't be reached (offline, blocked, or a sandboxed viewer), the app says so and falls back to a built-in snapshot of nine listings from Dec 18, 2026.
- Listing text is untrusted input: it is only escaped, scored and displayed, and only `https:` links are clickable.
- Descriptions belong to their creators. The app links back instead of republishing them.

### Purchase check
Your shortlist is checked against the event rules: at least 3 purchases from 3 different creators, within 100 credits, never your own work (set your handle in the sidebar; matching is by creator name). The event page states both "3 creations from 3 different people" and "2 purchases from 2 different people", so the check uses 3. Prices and rules can change: confirm them on the live shelf and event page. Free (0-credit) listings are counted as purchases here, which you should confirm with the organizers.

## Tests
```bash
AGENT_MAILBOX=0 python -m unittest tests.test_core tests.test_pipeline   # logic + five agents talking
pip install -r requirements-dev.txt && playwright install chromium
python tests/test_web.py        # UI, drag stamps, JS/Python parity for scores, plans, stories, goss meter
python tools/build_web.py       # regenerate web/index.html from tools/index.template.html
python demo/make_assets.py shots   # regenerate the screenshots
python demo/make_gif.py            # regenerate the swipe animation
```

## Repo map
```
agents/   matcher.py planner.py tea.py orchestrator.py common.py     the four uAgents
core/     matching.py tea.py spill_engine.py                          shared logic (spill_engine vendored from spill-the-tea-agent)
web/      index.html                                                   the app (generated from tools/index.template.html)
docs/index.html                                                        same app, served by GitHub Pages
demo/     run_local_demo.py make_assets.py                             local multi-agent run, screenshots, video script
docs/     images/ architecture.svg agent-transcript.txt DEMO_SCRIPT.md
tests/    test_core.py test_pipeline.py test_web.py
```

## Honest limits
- Fit scores and the goss meter are keyword heuristics for fun and orientation, not evaluations of an agent.
- Sample profiles are fictional. Capabilities of marketplace listings are inferred from their text; availability and purchases are never verified.
- The built-in story is template narration of your plan. Model-written stories need an `ASI_ONE_API_KEY` and send source text to ASI:One.
- Agentverse registration and ASI:One discovery are manual steps that the tests do not cover; the agent-to-agent run was tested locally, not over the live network.

## Credits
Repo: <https://github.com/shivambhatt35/agentmatch-studio>. Builds on the author's earlier projects [AgentMatch](https://github.com/shivambhatt35/agentmatch), [Spill the Tea](https://github.com/shivambhatt35/spill-the-tea-agent) and [AgentNet](https://github.com/shivambhatt35/agentnet-intranet). Marketplace listings shown in the demo belong to their creators on SUBLET.

### 🛒 Purchased creations (fill in before submitting)
| Creation | Creator | Credits | How we used it |
|---|---|---|---|
| _fill in_ | _fill in_ | | |
| _fill in_ | _fill in_ | | |
| _fill in_ | _fill in_ | | |

## Put the agents on Agentverse (mailbox)

```bash
git clone https://github.com/shivambhatt35/agentmatch-studio && cd agentmatch-studio
bash start_agents.sh matcher     # or: bash start_agents.sh   (all three agents)
```

Each agent prints an `agent1...` address and an "Agent inspector" link. Open the link, click **Connect**, then **Mailbox**, then **Finish**. The agent then shows up in your Agentverse account at `https://agentverse.ai/agents/details/<agent1...address>/profile`. Keep the terminal open while the agent should be reachable. `hosted/agentmatch_agent.py` is a single-file copy of AgentMatch for hosts that take one file.
