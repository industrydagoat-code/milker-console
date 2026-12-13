from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path="/tmp/chromium",args=["--no-sandbox"])
 t=b.new_page();t.on("pageerror",lambda e:print("ERR",e,flush=True));t.goto("http://localhost:8080")
 t.wait_for_selector("#count8",timeout=5000)
 print(t.inner_text("body")[:420],flush=True)
 for w,h in [(1366,768),(1280,720),(1024,600),(800,1280),(1200,800),(390,844)]:
  t.set_viewport_size(dict(width=w,height=h));t.wait_for_timeout(350)
  print(w,t.evaluate("""[document.documentElement.scrollHeight,document.documentElement.scrollWidth,...[...document.querySelectorAll('.tile8,#call8,#price8,body,#stage')].map(x=>[x.id,x.scrollHeight-x.clientHeight,x.scrollWidth-x.clientWidth])]"""),flush=True)
  t.screenshot(path=f"/tmp/desk{w}.png")
 t.set_viewport_size(dict(width=1366,height=768))
 t.evaluate("window.savedCanvas=$('canvas0')")
 t.click('#tile-prices .move8');t.click('#tile-calls .move8')
 t.focus('#plotTools select');print(t.inner_text('#count8'));t.wait_for_timeout(3000);print(t.inner_text('#count8'),t.evaluate("[savedCanvas===$('canvas0'),gear.order,err]"))
 for i in range(1,14):
  t.evaluate("go("+str(i)+")");t.wait_for_timeout(180)
 print(t.inner_text('#main')[:290])
 t.evaluate('go(0)');t.wait_for_timeout(300);print(t.inner_text('#count8'));b.close()
