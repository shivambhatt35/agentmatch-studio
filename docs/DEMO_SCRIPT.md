# 3-minute demo script (2:30 spoken, 30 s spare)
The event asks: **what you built, what you bought, who made it.** Practise once with the app open at `web/index.html` (or the live link) and a terminal ready.

| Time | On screen | Say |
|---|---|---|
| 0:00 | Title / app header | "We have 100 credits, a marketplace full of agents and one evening. AgentMatch Studio answers: which agents do I need, who does what, and how do I demo it? Match, Plan, Spill." |
| 0:15 | Type the goal; needs chips appear | "I describe the goal. It detects the capabilities I need: research, API, design, voice." |
| 0:30 | Drag a card **right** (SPILL IT), then **left** (NOT MY TEA) | "Every agent is a card with a score and the reason for it. Drag right to spill it: the agent joins my cast and the goss meter heats up. Left is not my tea." |
| 0:55 | Point at the goss meter and the "fills a gap" banner | "The goss meter rises with the cast, gaps, backups and purchases. Cards that fill a gap in my team rise to the top." |
| 1:15 | Switch deck to *Marketplace shelf*, shortlist 3 listings | "Here is what we **bought**: [creation 1] by [creator], [creation 2] by [creator], [creation 3] by [creator]." (use your real purchases) |
| 1:40 | Purchase check turns green; show own listing flagged | "The checker enforces the rules: three creators, within 100 credits, never our own work." |
| 1:55 | Hand-off plan, then **Spill the tea** | "Plan gives every need an owner and a backup. Spill turns it into a story that only uses our data." |
| 2:15 | Terminal: `python demo/run_local_demo.py` (or ASI:One chat with the Showrunner) | "Behind it, four uAgents talk over the Agent Chat Protocol: the Showrunner asks AgentMatch, TeamPlanner and Spill the Tea, and sends one report back." |
| 2:35 | Architecture slide | "Built by [your name]. Purchased parts by [creators]. Thank you." |

**Tips:** keep the story under 20 s; if live ASI:One is slow, show the terminal transcript (`docs/agent-transcript.txt`). Say plainly that scores are keyword heuristics.
**Video:** `python demo/make_assets.py video` can render a captioned screen-recording version (needs ffmpeg); record your own voice-over for the final submission.
