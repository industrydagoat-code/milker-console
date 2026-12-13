"""Run with Playwright and CHROME set. Simulated Telegram host only."""
import tempfile,threading,time,os
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_boards import signed
from app import Service
from mobile import Mobile,ThreadingHTTPServer
with tempfile.TemporaryDirectory() as d,ThreadingHTTPServer(("127.0.0.1",0),Mobile) as srv,sync_playwright() as p:
    srv.token="mock";srv.owner=41;srv.domain="test.invalid"
    s=srv.service=Service(Path(d)/"a.db",True);s.begin()
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    b=p.chromium.launch(executable_path=os.getenv("CHROME"),args=["--no-sandbox"])
    t=b.new_page()
    errors=[]
    t.on("pageerror",lambda e:errors.append(e))
    t.route("https://telegram.org/**",lambda r:r.fulfill(content_type="application/javascript",body="window.Telegram={WebApp:{expand(){},ready(){},initData:'"+signed("mock",41,int(time.time()))+"'}}"))
    def proxy(r):
        response=r.fetch(url=r.request.url.replace("https://test.invalid",f"http://127.0.0.1:{srv.server_port}"),headers={**r.request.headers,"origin":"https://test.invalid"})
        r.fulfill(response=response)
    t.route("https://test.invalid/**",proxy)
    t.goto("https://test.invalid/")
    t.wait_for_timeout(500);print(t.inner_text("#sync"),errors)
    t.wait_for_selector("#chart",timeout=4000)
    for width in (360,800,1366):
        t.set_viewport_size(dict(width=width,height=800))
        for i in range(9):
            t.locator("#tabs button").nth(i).click()
            if not i:
                t.locator("#coins button").nth(1).click()
                t.click("#down")
                assert "DOWN ask" in t.inner_text("#main")
            assert t.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print("All views",width)
    assert not errors,errors
    b.close();srv.shutdown();s.db.c.close()
