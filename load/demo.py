"""Capture the web demo on a disposable database."""
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

out = Path("evidence")
out.mkdir(exist_ok=True)
base = "http://127.0.0.1:8095"
with subprocess.Popen([sys.executable, "app.py", "--no-browser", "--db", str(out/"demo.sqlite3")]) as proc:
    try:
        for _ in range(100):
            try:
                with urlopen(base + "/metrics", timeout=2) as r:
                    if r.status == 200:
                        break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError("Demo failed to start")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            size = {"width":1120, "height":800}
            ctx = browser.new_context(viewport=size, record_video_dir=str(out), record_video_size=size)
            page = ctx.new_page()
            page.goto(base)
            page.get_by_text("Search MISS", exact=False).wait_for()
            page.wait_for_timeout(3000)
            page.get_by_text("Refresh listings").click()
            page.get_by_text("Search HIT", exact=False).wait_for()
            page.wait_for_timeout(3500)
            page.locator("#price").fill("14000")
            page.wait_for_timeout(1500)
            page.get_by_text("Save price").click()
            page.get_by_text("Saved. Search MISS", exact=False).wait_for()
            assert "₹14,000" in page.locator("#metrics").inner_text()
            assert "₹14,000" in page.locator("#detail").inner_text()
            assert "₹14,000" in page.locator("#rows tr").first.inner_text()
            page.screenshot(path=str(out/"price-update.png"))
            page.wait_for_timeout(4000)
            page.get_by_text("Refresh listings").click()
            page.get_by_text("Search HIT", exact=False).wait_for()
            page.wait_for_timeout(3500)
            page.locator("#kind").select_option("resale")
            page.get_by_text("Refresh listings").click()
            page.get_by_text("Details MISS", exact=False).wait_for()
            page.wait_for_timeout(3500)
            video = page.video
            ctx.close()
            raw = video.path()
            browser.close()
        subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(raw),"-c:v","libx264",
                        "-pix_fmt","yuv420p","-movflags","+faststart",str(out/"property-desk.mp4")],check=True)
    finally:
        proc.terminate()
