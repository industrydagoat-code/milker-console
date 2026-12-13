"""Optional integration checks. Explicit --live starts a separate temporary paper DB."""

import json, os, time, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from app import Service, Handler, ThreadingHTTPServer, spawn
from preview import export

work = Path(os.getenv("CHECK_DIR", "/tmp/milker-check")).resolve()
work.mkdir(exist_ok=True)
screens = work / "screens"
screens.mkdir(exist_ok=True)
if "--live" in sys.argv:
    db = work / "capture.sqlite"
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    s = srv.service = Service(db, True)
    spawn(s.run)
    spawn(srv.serve_forever)
    url = "http://127.0.0.1:" + str(srv.server_port)
    started = time.time()
    while True:
        d = s.state()
        print(
            "Waiting",
            int(time.time() - started),
            d["ws"],
            list(d.get("frame", {}).get("quotes", {})),
            [
                (a, len(z["bars"]), len(z["prints"]), z["errors"])
                for a, z in d["markets"].items()
            ],
            flush=True,
        )
        if time.time() - started > 165:
            break
        if (
            len(d.get("frame", {}).get("quotes", {})) == 4
            and all(
                len(z["bars"]) == 4 and z["prints"] and z.get("spot")
                for z in d["markets"].values()
            )
            and time.time() - started > 70
        ):
            break
        time.sleep(6)
    (work / "state.json").write_text(json.dumps(d))
    export(json.loads((work / "state.json").read_text()),work / "capture.sqlite",work / "preview.html")
else:
    url = (Path(__file__).resolve().parent / "Milker-Preview.html").as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROME"), args=["--disable-gpu"]
    )
    t = b.new_page(viewport={"width": 1536, "height": 864})
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.set_default_timeout(6000)
    t.goto(url)
    t.wait_for_selector("#canvas0")
    print(t.locator("body").inner_text()[:700], flush=True)

    def shot(n, w, h):
        t.set_viewport_size(dict(width=w, height=h))
        t.wait_for_timeout(300)
        width = t.evaluate("document.documentElement.scrollWidth")
        t.screenshot(path=str(screens / (n + ".png")), full_page=True)
        print("Captured", n, width, w, errors, flush=True)
        assert width <= w

    shot("classic-quantum", 1536, 864)
    for a in ["XRP", "ETH", "SOL", "BTC"]:
        t.locator(".asset").filter(has_text=a).first.click()
        assert t.evaluate("coin(0)") == a
        assert a in t.locator("#part-vitals").inner_text()
    t.get_by_text("Dual View", exact=True).first.click()
    t.locator('[aria-label="Second market"]').select_option("BTC")
    t.locator("#part-chart").get_by_text("15m", exact=True).last.click()
    assert t.evaluate("settings(1).g===900 && settings(0).g===60")
    t.locator("#canvas0").hover()
    assert t.evaluate("cross!==null")
    t.locator("#part-chart").get_by_text("Customize chart", exact=True).first.click()
    t.locator("dialog select").first.select_option("Heikin-Ashi")
    t.get_by_text("Done", exact=True).click()
    t.reload()
    t.wait_for_selector("#canvas1")
    assert t.evaluate("settings(0).style==='Heikin-Ashi'")
    shot("dual-chromebook", 1366, 768)
    t.get_by_text("Single", exact=True).first.click()
    for template, theme, name in [
        ("Milker Command Center", "Milker X", "command-milker-x"),
        ("Milker Fusion", "Light", "fusion-light"),
        ("Milker Classic", "Dark", "classic-dark"),
    ]:
        t.locator("#template").select_option(template)
        t.locator("#theme").select_option(theme)
        t.reload()
        t.wait_for_selector("#canvas0")
        assert (
            t.locator("#theme").input_value() == theme
            and t.locator("#template").input_value() == template
        )
        shot(name, 1366, 768)
    t.locator("#foot").get_by_text("Custom layout").click()
    t.locator("dialog select").first.select_option("4")
    t.get_by_text("Done", exact=True).click()
    assert t.evaluate("L.widths.vitals===4")
    t.locator("#foot").get_by_text("Snapshots").click()
    t.fill("#snap", "test")
    t.get_by_text("Save snapshot").click()
    t.get_by_text("Load", exact=True).click()
    t.locator("#health").click()
    t.keyboard.press("Escape")
    for w, h, n in [(800, 1280, "tablet"), (390, 844, "phone"), (360, 800, "small")]:
        t.set_viewport_size({"width": w, "height": h})
        t.reload()
        t.wait_for_selector("#canvas0")
        shot(n, w, h)
    for page in ["Bots", "Brain & Intelligence", "Alerts", "Settings"]:
        t.locator("#nav").get_by_text(page, exact=True).click()
        shot(page.split(" ")[0] + "-phone", 390, 844)
        if page == "Bots":
            t.get_by_text("Story replay", exact=True).click()
            t.keyboard.press("Escape")
            shot("bots", 1440, 900)
        if page == "Brain & Intelligence":
            t.get_by_text("Peer test & missed alternatives").click()
            t.wait_for_selector("dialog table")
            t.keyboard.press("Escape")
            t.get_by_text("Forward test", exact=True).click()
            t.wait_for_selector("dialog table")
            assert "$11.41" in t.locator("dialog").inner_text()
            t.keyboard.press("Escape")
            t.get_by_text("Historical", exact=True).click()
            t.wait_for_selector("dialog table")
            t.keyboard.press("Escape")
        if (
            page == "Alerts"
            and t.locator(".feed").count()
            and t.evaluate("D.alerts.length")
        ):
            t.locator(".feed").first.click()
            t.get_by_text("Open in Dual View").click()
            t.wait_for_selector("#canvas1")
    t.locator("#nav").get_by_text("Terminal", exact=True).click()
    t.locator("#foot").get_by_text("Custom layout").click()
    t.get_by_text("Factory reset").click()
    t.get_by_text("Done", exact=True).click()
    t.locator("#foot").get_by_text("Save Default").click()
    t.locator("#foot").get_by_text("Auto Save", exact=False).click()
    assert t.evaluate("prefs.auto===false")
    assert not errors, errors
    print("Browser checks passed", b.version, flush=True)
    b.close()
