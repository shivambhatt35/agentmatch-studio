"""Browser tests for web/index.html. Needs: pip install playwright && playwright install chromium"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import matching
from core.tea import story_from_plan, goss_meter

PAGE = (ROOT / "web" / "index.html").as_uri() + "?offline"
LIVE_PAGE = (ROOT / "web" / "index.html").as_uri()
GOALS = ["Build a research assistant with AI and APIs", "maintain a capital campaign", "podcast voice narration for my pitch deck",
         "LLM webhooks and a nice UI", "trade crypto with risk checks", "", "plan the team workflow and write docs"]
PROFILES = [{"skills": ["research", "ai"]}, {"skills": ["design", "ui", "product"], "role": "Product & design", "bio": "Makes ideas delightful."},
            {"skills": ["api", "apis", "coding"], "role": "engineer", "bio": "builds research tools"}, {"skills": []}, {"skills": ["Voice", " podcasts "]},
            {"skills": [], "role": "x", "bio": "y", "text": "a long listing that does research with an API and a voice demo"}]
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
        check("no JS errors at end", not errs, errs)
        # ---- live catalog (mocked): conversion, search, kind filter, info panel, hostile content
        AGENT = "agent1" + "q" * 40
        fake = {"settings": {}, "statistics": {}, "points_leaderboard": [], "listings": [
            {"id": "a1", "creator_label": "alice", "name": "🔭 Scout: finds sources", "description": "Does research and summarization over papers. Agent " + AGENT, "type": "agent", "price": 30, "points": 5, "buyer_count": 7, "public_url": "https://example.com/scout"},
            {"id": "a2", "creator_label": "bob", "name": "<img src=x onerror=window.__pwned=1> Evil", "description": "<script>window.__pwned=1</script> design and ui work", "type": "skill", "price": 10, "points": 0, "buyer_count": 0, "public_url": "javascript:window.__pwned=1"},
            {"id": "a3", "creator_label": "carol", "name": "Scout: other", "description": "voice podcast narration", "type": "agent", "price": 20, "points": 1, "buyer_count": 2, "public_url": None},
            {"id": "a4", "creator_label": "shivam_bhatt", "name": "Mine: my own agent", "description": "api and coding", "type": "mini_project", "price": 40, "points": 9, "buyer_count": 1, "public_url": ""}]}
        pg2 = b.new_page(viewport={"width": 1280, "height": 1000}); e2 = []
        pg2.on("pageerror", lambda e: e2.append(str(e)))
        pg2.route("**/api/marketplace/catalog", lambda route: route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps(fake)))
        pg2.goto(LIVE_PAGE); pg2.evaluate("localStorage.clear()"); pg2.reload(); pg2.wait_for_timeout(800)
        check("live catalog status shown", "Live from SUBLET: 4 listings" in pg2.locator("#catstat").inner_text(), pg2.locator("#catstat").inner_text())
        pg2.select_option("#source", "shelf"); pg2.wait_for_timeout(300)
        names = pg2.evaluate("AM.state.queue.map(a=>a.name)")
        check("deck is the live catalog", len(names) == 4 and "Scout (alice)" in names and "Scout (carol)" in names, names)
        pg2.fill("#q", "evil"); pg2.wait_for_timeout(500); check("search filters", pg2.evaluate("AM.state.queue.length") == 1)
        pg2.click("#info"); check("info panel shows the description as plain text", "<script>" in pg2.locator("#idesc").inner_text() and pg2.locator("#idialog script").count() == 0)
        check("javascript: link is rejected", pg2.locator("#ilink a").count() == 0)
        check("no script ran from listing text", pg2.evaluate("window.__pwned") is None and pg2.locator("#deck img").count() == 0 and not e2, e2)
        pg2.fill("#q", "scout"); pg2.wait_for_timeout(400)
        tea = pg2.locator("#agenttea").inner_text()
        check("per-agent tea is about the card shown", "Scout" in pg2.locator("#agenttea h3").inner_text() and "does research and summarization" in tea.lower().replace("it does", "does") or "research" in tea.lower(), tea[:200])
        check("per-agent tea uses listing facts", "alice" in tea and "30 credits" in tea and "7 builders" in tea and "Agentverse address" in tea, tea)
        pg2.fill("#q", "evil"); pg2.wait_for_timeout(400)
        check("per-agent tea escapes hostile text", pg2.locator("#agenttea img").count() == 0 and pg2.locator("#agenttea script").count() == 0 and pg2.evaluate("window.__pwned") is None)
        pg2.click("#iclose"); pg2.fill("#q", ""); pg2.select_option("#kind", "skill"); pg2.wait_for_timeout(400)
        check("kind filter", pg2.evaluate("AM.state.queue.map(a=>a.kind)") == ["skill"])
        pg2.select_option("#kind", ""); pg2.fill("#q", "scout"); pg2.wait_for_timeout(400); pg2.click("#info")
        check("https link + agent address surfaced", pg2.locator("#ilink a").count() == 1 and AGENT in pg2.locator("#ilink").inner_text() and "7 builders acquired" in pg2.locator("#imeta").inner_text())
        pg2.click("#iclose"); pg2.fill("#q", "mine"); pg2.wait_for_timeout(400); pg2.click("#like"); pg2.wait_for_timeout(400)
        check("own live listing is flagged", "is yours" in pg2.locator("#rules").inner_text())
        pg2.fill("#q", ""); pg2.click("#export"); ex = json.loads(pg2.locator("#xjson").input_value())
        check("export carries creator and price", ex["members"][0]["creator"] == "shivam_bhatt" and ex["members"][0]["price_credits"] == 40)
        pg2.close()
        # unreachable catalog falls back to the snapshot
        pg3 = b.new_page(); pg3.route("**/api/marketplace/catalog", lambda route: route.abort()); pg3.goto(LIVE_PAGE); pg3.wait_for_timeout(800)
        check("falls back to snapshot when SUBLET is unreachable", "built-in snapshot of 9" in pg3.locator("#catstat").inner_text(), pg3.locator("#catstat").inner_text()); pg3.close()
        b.close()
    print("\nFAILED:", fails or "none"); return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
