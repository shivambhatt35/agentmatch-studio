"""Record the looping swipe illustration used in the README -> docs/images/swipe-demo.gif
    python demo/make_gif.py        (needs playwright + ffmpeg)"""
import pathlib, shutil, subprocess, tempfile
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "index.html").as_uri()
OUT = ROOT / "docs" / "images" / "swipe-demo.gif"

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto(PAGE); pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(500)
    pg.select_option("#source", "sample"); pg.wait_for_timeout(400)
    clip = pg.evaluate("""()=>{const a=document.getElementById('meter').getBoundingClientRect(),b=document.querySelector('.actions').getBoundingClientRect();
      return {x:Math.max(0,a.left-30),y:a.top+scrollY-8,width:a.width+60,height:b.bottom-a.top+20}}""")
    tmp = pathlib.Path(tempfile.mkdtemp()); n = [0]
    def snap(k=1):
        for _ in range(k):
            pg.screenshot(path=str(tmp / f"{n[0]:03d}.png"), clip=clip, full_page=True); n[0] += 1
    def drag(dx):
        box = pg.locator("#deck").bounding_box(); x, y = box["x"] + box["width"] / 2, box["y"] + 110
        pg.mouse.move(x, y); pg.mouse.down()
        for i in range(1, 9): pg.mouse.move(x + dx * i / 8, y); snap()
        snap(4); pg.mouse.up(); pg.wait_for_timeout(450); snap(3)
    snap(5)
    drag(220); drag(220); drag(-220); drag(220)
    snap(8)
    fps = 8
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp / "%03d.png"), "-vf",
                    "scale=520:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4", "-loop", "0", str(OUT)], check=True)
    shutil.rmtree(tmp, ignore_errors=True); b.close()
print("wrote", OUT, OUT.stat().st_size // 1024, "KB")
