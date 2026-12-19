"""Browser tests for web/index.html. Needs: pip install playwright && playwright install chromium"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import matching
from core.tea import story_from_plan, goss_meter

PAGE = (ROOT / "web" / "index.html").as_uri()
GOALS = ["Build a research assistant with AI and APIs", "maintain a capital campaign", "podcast voice narration for my pitch deck",
         "LLM webhooks and a nice UI", "trade crypto with risk checks", "", "plan the team workflow and write docs"]
PROFILES = [{"skills": ["research", "ai"]}, {"skills": ["design", "ui", "product"], "role": "Product & design", "bio": "Makes ideas delightful."},
            {"skills": ["api", "apis", "coding"], "role": "engineer", "bio": "builds research tools"}, {"skills": []}, {"skills": ["Voice", " podcasts "]}]
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name, extra if not cond else "")
    if not cond: fails.append(name)

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1280, "height": 1000}); errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "fonts.googleapis" not in m.text and "ERR_" not in m.text else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(PAGE); pg.evaluate("localStorage.clear()"); pg.reload()
        check("no JS errors on load", not errs, errs)
        bad = []
        for g in GOALS:
            for pr in PROFILES:
                js = pg.evaluate("([g,p])=>{const s=AM.scoreProfile(g,p);return [s.score,s.matched,s.needs,AM.explain(s)]}", [g, pr]); py = matching.score_profile(g, pr)
                if js != [py["score"], py["matched"], py["needs"], matching.explain(py)]: bad.append((g, pr))
        check("JS/Python scoring parity (%d)" % (len(GOALS) * len(PROFILES)), not bad, bad[:1])
        team = [{"name": "Nova", "skills": ["research", "ai"]}, {"name": "Byte", "skills": ["api", "coding", "ai"]}, {"name": "Zed", "skills": ["ai"]}]
        buys = [{"name": "JudgeIQ", "creator": "venkat"}, {"name": "Santa Voice", "creator": "santa_claus"}, {"name": "Slides", "creator": "sid"}]
        for g in ["research with AI and a UI and APIs", "ai", "voice and api", "zzz nothing here"]:
            plan = matching.plan_team(g, team)
            js_plan = pg.evaluate("([g,t])=>AM.planTeam(g,t)", [g, team])
            check("plan parity: " + g, js_plan["steps"] == plan["steps"] and js_plan["gaps"] == plan["gaps"])
            for bs in (None, buys[:1], buys):
                js_story = pg.evaluate("([g,pl,t,b])=>AM.storyFromPlan(g,pl,t,b)", [g, plan, team, bs or []])
                check("story parity: %s / %d buys" % (g, len(bs or [])), js_story == story_from_plan(g, plan, team, bs), js_story[:80])
        for bs in (None, buys):
            for t in (team[:1], team, []):
                pl = matching.plan_team("research with AI and a UI", t); js = pg.evaluate("([pl,b])=>AM.gossMeter(pl,b)", [pl, bs or []]); py = goss_meter(pl, bs)
                check("goss meter parity (%d members, %d buys)" % (len(t), len(bs or [])), (js["score"], js["label"], js["parts"]) == (py["score"], py["label"], py["parts"]), (js, py))
        # swipe flow
        check("deck shows a card", pg.locator("#deck .agentname").count() == 1)
        pg.click("#like"); pg.wait_for_timeout(400); check("like adds", pg.locator("#count").inner_text() == "1")
        pg.click("#undo"); check("undo", pg.locator("#count").inner_text() == "0")
        pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(400); check("arrow like", pg.locator("#count").inner_text() == "1")
        box = pg.locator("#deck").bounding_box(); cx, cy = box["x"] + box["width"] / 2, box["y"] + 100
        pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 60, cy, steps=4); pg.mouse.move(cx + 220, cy, steps=6); pg.mouse.up(); pg.wait_for_timeout(500)
        check("drag swipes", pg.locator("#count").inner_text() == "2")
        m1 = int(pg.locator("#mlabel").inner_text().split(" /")[0]); check("goss meter rises with the cast", m1 > 0, m1)
        pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx - 120, cy, steps=5); check("left drag shows NOT MY TEA stamp", pg.locator("#deck").get_attribute("data-dir") == "pass")
        pg.mouse.move(cx + 120, cy, steps=8); check("right drag shows SPILL IT stamp", pg.locator("#deck").get_attribute("data-dir") == "like")
        pg.mouse.move(cx, cy, steps=3); pg.mouse.up(); pg.wait_for_timeout(300)
        # demo team + stages + story + stale handling + rules
        pg.click("#demo"); pg.wait_for_timeout(500)
        check("demo team loaded (6)", pg.locator("#count").inner_text() == "6")
        check("steps 1 and 2 lit", pg.locator(".step.on").count() == 2)
        check("rules green for demo team", pg.locator("#rules .rule.ok").count() == 3, pg.locator("#rules").inner_text()[:120])
        pg.click("#spill"); pg.wait_for_timeout(200)
        story = pg.locator("#story").inner_text(); check("story rendered with cast + shelf purchases", "Nova, Byte" in story and "JudgeIQ by venkataadityajayarama_" in story, story[:100])
        check("step 3 lit", pg.locator(".step.on").count() == 3)
        pg.click("#team button[data-remove]"); pg.wait_for_timeout(300)
        check("story resets when team changes", "Spill again" in pg.locator("#story").inner_text() and pg.locator(".step.on").count() == 2)
        # own listing flag + XSS + export
        pg.select_option("#source", "shelf")
        for _ in range(12):
            if pg.locator("#deck .agentname").inner_text() == "AgentNet": pg.click("#like"); pg.wait_for_timeout(300); break
            pg.click("#pass"); pg.wait_for_timeout(300)
        check("own listing flagged", "AgentNet is yours" in pg.locator("#rules").inner_text())
        pg.click("#export"); data = json.loads(pg.locator("#xjson").input_value()); check("export panel has plan/coverage/check", all(k in data for k in ("members", "coverage", "plan", "marketplace_check")))
        pg.click("#xclose"); pg.fill("#goal", "persist me research"); pg.wait_for_timeout(500)
        pg.reload(); check("team persists", int(pg.locator("#count").inner_text()) >= 5); check("goal persists", pg.locator("#goal").input_value() == "persist me research")
        pg.click("#add"); pg.fill("#name", "<img src=x onerror=alert(1)>"); pg.fill("#address", "agent1" + "q" * 40); pg.fill("#skills", "api"); pg.click("#addform button.primary"); pg.wait_for_timeout(300)
        pg.select_option("#source", "custom"); check("custom profile escaped", pg.locator("#deck img").count() == 0)
        check("no JS errors at end", not errs, errs); b.close()
    print("\nFAILED:", fails or "none"); return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
