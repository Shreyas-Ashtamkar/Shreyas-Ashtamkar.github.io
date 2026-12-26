import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import nav
import os,tempfile
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':420,'height':800});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.abort())
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(B,wait_until='load'); pg.wait_for_function("navigator.serviceWorker.ready.then(()=>true)",timeout=8000)
    pg.wait_for_timeout(800)
    print('controlled after claim:',pg.evaluate("!!navigator.serviceWorker.controller"),'caches',pg.evaluate("caches.keys()"))
    ctx.set_offline(True)
    pg.reload(wait_until='load'); pg.wait_for_timeout(500)
    print('offline title:',pg.title(),'menu visible',pg.locator('#menu').is_visible())
    # the reactor menu works offline
    pg.click('#vPlay'); pg.wait_for_timeout(1200); pg.click('[data-go=solo]'); pg.wait_for_timeout(1200); pg.click('#vSolo'); pg.wait_for_selector('#menu',state='hidden'); pg.locator('.cell').nth(0).click(); pg.wait_for_timeout(1800)
    print('offline game moves',pg.evaluate("CR.S.moves"))
    m=ctx.new_page(); r=m.goto(B+'manifest.webmanifest'); print('manifest',r.status,m.evaluate("document.body.innerText.length>50"))
    print('errors',errs)
    br.close()
