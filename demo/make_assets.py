"""Regenerate screenshots (docs/images) and the demo video (docs/demo.mp4).
    python demo/make_assets.py shots | video | all
Needs: playwright (+ chromium) and ffmpeg. Run `python demo/run_local_demo.py` first so docs/agent-transcript.txt is current."""
import html, pathlib, shutil, subprocess, sys, tempfile
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "index.html").as_uri()
IMG = ROOT / "docs" / "images"
GOAL = "Build a research assistant with APIs and a polished UI, then pitch it with a voice demo"
TRANSCRIPT = (ROOT / "docs" / "agent-transcript.txt").read_text()
SVG = (ROOT / "docs" / "architecture.svg").read_text()

def trace_lines():
    a = TRANSCRIPT.index("AGENT TRACE"); b = TRANSCRIPT.index("FINAL REPORT")
    return [l for l in TRANSCRIPT[a:b].splitlines()[2:] if l.strip()]
def report_lines():
    return TRANSCRIPT[TRANSCRIPT.index("FINAL REPORT"):].splitlines()[2:]

def terminal_html(lines, title="local run · 5 agents, real Agent Chat Protocol messages"):
    body = "\n".join(html.escape(l) for l in lines)
    return ("<style>body{margin:0;background:#0b0c12;font-family:'DejaVu Sans Mono',monospace}.w{max-width:1100px;margin:30px auto;background:#14161f;border:1px solid #2c3042;border-radius:16px;overflow:hidden}"
            ".h{background:#1c1e2c;padding:12px 18px;color:#a6a8b8;font-size:14px}pre{margin:0;padding:22px;color:#d7e7c4;font-size:15px;line-height:1.55;white-space:pre-wrap}</style>"
            f"<div class=w><div class=h>● ● ●  {html.escape(title)}</div><pre>{body}</pre></div>")

def left_col_clip(pg):
    r = pg.evaluate("""()=>{const a=document.getElementById('meter').getBoundingClientRect(),b=document.querySelector('.actions').getBoundingClientRect();
      return {x:Math.max(0,a.left-40),y:a.top+scrollY-10,width:a.width+80,height:b.bottom-a.top+30}}""")
    return r

def shots(pg):
    IMG.mkdir(parents=True, exist_ok=True)
    pg.goto(PAGE); pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(500)
    pg.screenshot(path=str(IMG / "01-match.png"))
    box = pg.locator("#deck").bounding_box(); x, y = box["x"] + box["width"] / 2, box["y"] + 110
    pg.click("#like"); pg.wait_for_timeout(500); pg.click("#like"); pg.wait_for_timeout(900)
    box = pg.locator("#deck").bounding_box(); x, y = box["x"] + box["width"] / 2, box["y"] + 110
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 90, y, steps=6); pg.mouse.move(x + 200, y, steps=6); pg.wait_for_timeout(300)
    pg.screenshot(path=str(IMG / "09-swipe-right-spill-it.png"), clip=left_col_clip(pg), full_page=True)
    pg.mouse.move(x - 200, y, steps=10); pg.wait_for_timeout(300)
    pg.screenshot(path=str(IMG / "10-swipe-left-not-my-tea.png"), clip=left_col_clip(pg), full_page=True)
    pg.mouse.move(x, y, steps=4); pg.mouse.up(); pg.wait_for_timeout(300)
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(400)
    pg.click("#demo"); pg.wait_for_timeout(2600)
    pg.locator(".aside").screenshot(path=str(IMG / "02-team-plan-rules.png"))
    pg.click("#spill"); pg.wait_for_timeout(300)
    pg.locator("#teasec").screenshot(path=str(IMG / "03-spill-the-tea.png"))
    pg.select_option("#source", "shelf"); pg.wait_for_timeout(300)
    pg.locator("#deck").screenshot(path=str(IMG / "04-marketplace-card.png"))
    pg.evaluate("window.scrollTo(0,0)"); pg.select_option("#source", "all"); pg.wait_for_timeout(300)
    pg.screenshot(path=str(IMG / "05-full-page.png"), full_page=True)
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
    pg.screenshot(path=str(IMG / "06-mobile.png"), full_page=True)
    pg.set_viewport_size({"width": 1280, "height": 900})
    pg.set_content(f"<body style='margin:0;background:#11121b'>{SVG.replace('<svg ', '<svg style=\"width:1200px;display:block\" ', 1)}</body>"); pg.wait_for_timeout(200)
    pg.set_viewport_size({"width": 1200, "height": 560}); pg.screenshot(path=str(IMG / "07-architecture.png"))
    pg.set_viewport_size({"width": 1180, "height": 900}); pg.set_content(terminal_html(["$ python demo/run_local_demo.py", "", *trace_lines(), "", *report_lines()]))
    pg.screenshot(path=str(IMG / "08-agent-to-agent-transcript.png"), full_page=True)

OVERLAY = """
(()=>{const s=document.createElement('style');s.textContent=`
#cap{position:fixed;left:50%;bottom:26px;transform:translateX(-50%);background:#000d;color:#fff;padding:14px 24px;border-radius:14px;font:600 22px/1.35 system-ui,sans-serif;max-width:86%;text-align:center;z-index:100;border:1px solid #caf78e55;display:none}
#scn{position:fixed;inset:0;background:#11121b;color:#f7f5ee;z-index:200;display:none;align-items:center;justify-content:center;flex-direction:column;font-family:system-ui,sans-serif;text-align:center;padding:40px}
#scn h1{font-size:64px;letter-spacing:-2px;margin:0 0 12px}#scn h1 em{font-style:normal;color:#caf78e}#scn p{font-size:24px;color:#c2c5da;max-width:900px;line-height:1.45;margin:8px 0}
#scn ul{list-style:none;padding:0;font-size:25px;text-align:left;line-height:1.9}#scn li:before{content:'✓ ';color:#caf78e;font-weight:800}`;document.head.appendChild(s);
const c=document.createElement('div');c.id='cap';document.body.appendChild(c);const n=document.createElement('div');n.id='scn';document.body.appendChild(n);
window.__cap=t=>{c.style.display=t?'block':'none';c.textContent=t||''};window.__scn=h=>{n.style.display=h?'flex':'none';n.innerHTML=h||''}})()"""

def video(browser, out_mp4):
    tmp = pathlib.Path(tempfile.mkdtemp())
    ctx = browser.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=str(tmp), record_video_size={"width": 1280, "height": 720})
    pg = ctx.new_page(); pg.goto(PAGE); pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(400); pg.evaluate(OVERLAY)
    W = pg.wait_for_timeout
    scene = lambda h, s: (pg.evaluate("h=>__scn(h)", h), W(int(s * 1000)), pg.evaluate("__scn('')"))
    cap = lambda t, s: (pg.evaluate("t=>__cap(t)", t), W(int(s * 1000)))
    show = lambda sel: pg.evaluate("s=>document.querySelector(s).scrollIntoView({behavior:'smooth',block:'center'})", sel)
    top = lambda: pg.evaluate("window.scrollTo({top:0,behavior:'smooth'})")
    scene("<h1>AgentMatch <em>Studio</em></h1><p style='font-size:36px;color:#caf78e;font-weight:700'>Match. Plan. Spill.</p><p>AgentVerse Winterhack · Fetch.ai uAgents · SUBLET marketplace</p>", 6)
    scene("<p style='font-size:32px;color:#f7f5ee'>You have 100 credits, a marketplace full of agents, and one evening.</p><p>Which agents do you actually need? Who does what? And how do you demo it so people remember?</p>", 8)
    cap("1 · MATCH: describe the goal. AgentMatch detects the capabilities it needs.", 3)
    pg.click("#goal", click_count=3); pg.type("#goal", GOAL, delay=38); W(3500); cap("Needs detected: research · api · design · voice · storytelling", 4); cap("", 0.2)
    pg.select_option("#source", "sample"); W(600)
    def drag(dx, hold=900):
        box = pg.locator("#deck").bounding_box(); x, y = box["x"] + box["width"] / 2, box["y"] + 110
        pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + dx * 0.4, y, steps=14); pg.mouse.move(x + dx, y, steps=14); W(hold); pg.mouse.up(); W(900)
    cap("Every agent is a card with a heuristic fit score and a reason. Drag it.", 3.5)
    cap("Drag RIGHT: SPILL IT. The agent joins your cast and the GOSS METER heats up.", 1)
    drag(230); W(1200)
    cap("Drag LEFT: NOT MY TEA. The agent is passed and the meter stays put.", 1)
    drag(-230); W(1200)
    cap("Cards that fill a gap in your team rise to the top.", 1.2)
    drag(230); W(1200); drag(230); W(1500)
    cap("The meter climbs with the cast, gaps (the plot thickens), backups and shelf purchases (plot twists).", 4.5)
    cap("Real SUBLET listings. Hackathon rule: buy from 3 different creators, within 100 credits, never your own work.", 5)
    pg.select_option("#source", "shelf"); W(1500)
    def pick(name):
        pg.click("#restart"); W(400)
        if not pg.evaluate("n=>AM.state.queue.some(a=>a.name===n)", name): return
        for _ in range(14):
            if pg.locator("#deck .agentname").inner_text() == name: break
            pg.click("#pass"); W(350)
        W(1300); pg.click("#like"); W(1500)
    for name in ["JudgeIQ", "Santa Voice", "Santa's Slides"]:
        pick(name)
    cap("The purchase check turns green: 3 purchases, 3 creators, 50 / 100 credits.", 3); show("#rules"); W(5500)
    top(); W(900)
    pg.click("#restart"); W(400)
    for _ in range(14):
        if pg.locator("#deck .agentname").inner_text() == "AgentNet": break
        pg.click("#pass"); W(350)
    cap("Your own listing is flagged: buying your own work does not count.", 3); W(1500); pg.click("#like"); W(1500); show("#rules"); W(3500)
    cap("2 · PLAN: every need gets an owner and a backup. Gaps are called out.", 3); show("#plan"); W(7500)
    cap("3 · SPILL: one narrator turns the plan into a story. Every line comes from your data.", 3)
    pg.click("#demo"); W(800); pg.click("#spill"); show("#story"); W(9000)
    cap("", 0.2)
    lines = trace_lines()
    pg.evaluate("h=>__scn(h)", terminal_html(["$ python demo/run_local_demo.py", ""]) + "<p style='font-size:20px;position:fixed;top:14px;width:100%'>Under the hood: four uAgents, real Agent Chat Protocol messages</p>")
    for i in range(len(lines)):
        pg.evaluate("h=>__scn(h)", "<p style='font-size:20px;position:fixed;top:14px;left:0;width:100%'>Under the hood: four uAgents, real Agent Chat Protocol messages</p>" + terminal_html(["$ python demo/run_local_demo.py", "", *lines[:i + 1]], "Showrunner ⇄ AgentMatch ⇄ TeamPlanner ⇄ Spill the Tea")); W(1000)
    W(2500); pg.evaluate("__scn('')")
    scene("<p style='font-size:28px'>Architecture</p><div style='width:1100px'>" + SVG.replace("<svg ", "<svg style='width:100%' ", 1) + "</div>", 9)
    scene("<h1>Match. Plan. <em>Spill.</em></h1><ul><li>4 uAgents on the Agent Chat Protocol, talking to each other</li><li>Plain-text and JSON in, ranked, planned and narrated out</li><li>A goss meter that shows how juicy your plan is</li><li>Hackathon purchase rules checked for you</li><li>Same logic in the browser and in the agents, parity-tested</li></ul>", 9)
    ctx.close()
    webm = next(tmp.glob("*.webm"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    with sync_playwright() as p:
        b = p.chromium.launch()
        if mode in ("shots", "all"):
            pg = b.new_page(viewport={"width": 1280, "height": 900}); shots(pg); pg.close(); print("screenshots done")
        if mode in ("video", "all"):
            video(b, ROOT / "docs" / "demo.mp4"); print("video done")
        b.close()
