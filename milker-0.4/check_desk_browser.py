from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox'])
 t=b.new_page()
 t.on("pageerror",lambda e:print('ERROR',e,flush=True))
 t.add_init_script("""window.spoken=[];Object.defineProperty(window,'speechSynthesis',{value:{resume(){},cancel(){},speak(u){spoken.push(u.text)}}});window.SpeechSynthesisUtterance=class{constructor(t){this.text=t}}""")
 t.goto('http://localhost:8080')
 t.wait_for_selector('#p-flow',timeout=7000)
 t.click('#speak');t.wait_for_timeout(300);print('audio',t.evaluate('[audio.state,voiceEnd,spoken]'))
 t.evaluate('window.testAudio=async()=>{for(let k of Object.keys(deskClips)){\n let bytes=Uint8Array.from(atob(deskClips[k]),c=>c.charCodeAt(0)), b=await audio.decodeAudioData(bytes.buffer);let peak=b.getChannelData(0).reduce((m,x)=>Math.max(m,Math.abs(x)),0);if(peak<.05||b.duration<.1)throw Error(k); }return Object.keys(deskClips).length};testAudio()')
 t.evaluate("prefs.speech='Device';spoken.length=0;D.alerts=[{ts:now()+.1,kind:'Paper WATCH',priority:3,text:'Thing 1',a:'BTC'}];notify()")
 assert not t.evaluate("spoken")
 t.evaluate("D.alerts=[{ts:now()+.2,words:['XRP','BUY','DOWN'],priority:3}];notify();notify()")
 assert t.evaluate("spoken")==["XRP BUY DOWN"]
 t.reload();t.wait_for_selector('#p-flow');t.wait_for_timeout(900)
 for width,height in [(1366,768),(800,1280),(1200,800),(390,844)]:
    t.set_viewport_size(dict(width=width,height=height))
    for i in range(12):
        t.evaluate('go('+str(i)+')')
        t.wait_for_timeout(120)
        if t.evaluate('document.documentElement.scrollWidth>innerWidth'):print('overflow',width,i)
        if i==0:
            t.screenshot(path='/tmp/view'+str(width)+'.png')
            assert "UP bid · qty" not in t.inner_text('body')
        if i==1:assert '$10 Challenge' not in t.inner_text('#main')
        if i==5:assert '$10 Challenge' in t.inner_text('#main')
    print('ok',width,flush=True)
 t.evaluate('go(0)')
 t.evaluate("""D.alerts=[{a:'XRP',ts:now()+.1,kind:'Paper WATCH',text:'test',priority:2}];notify();notify()""")
 print(t.evaluate('spoken'))
 b.close()
