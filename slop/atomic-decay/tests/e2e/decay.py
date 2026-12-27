import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import nav
import os,tempfile
import json,random,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def mk(ctx,name):
    pg=ctx.new_page(); pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('ad-settings',JSON.stringify({sound:false,speed:0.6,haptics:false,name:%s}));window.CR_AWAY_MS=1500;"%json.dumps(name))
    pg.goto(B,wait_until='load'); return pg
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':420,'height':800});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    A=mk(ctx,'Ann'); Bp=mk(ctx,'Bob')
    nav.host(A); A.wait_for_selector('#lbCode b')
    code=A.inner_text('#lbCode b'); nav.join(Bp,code); A.wait_for_timeout(900)
    pgs=[A,Bp]; dial=lambda pg:pg.inner_text('#lbRods .rod:has([data-k="decay"]) .cap b').lower()
    check=lambda ok,label:(print(('OK  ' if ok else 'BAD ')+label),ok or sys.exit(1))
    check([dial(pg) for pg in pgs]==['3 turns']*2,'decay is 3 turns by default, on host and guest')
    A.click('#lbRods [data-k="decay"]'); A.wait_for_timeout(400)
    check([dial(pg) for pg in pgs]==['4 turns']*2,'host changes decay, guest sees it')
    Bp.click('#bReady'); A.click('#bGo')
    for pg in pgs: pg.wait_for_function('CR.net.on',timeout=6000)
    check([pg.evaluate('[CR.S.decay,CR.S.powers]') for pg in pgs]==[[4,False]]*2,'the game uses the lobby rule, powers off')
    check(not any(pg.locator('#powers').is_visible() for pg in pgs),'no power buttons')
    random.seed(3); decays=0; blink=None
    for turn in range(120):
        if A.evaluate('CR.S.over'): break
        pg=pgs[A.evaluate('CR.S.cur')]
        pg.wait_for_function('CR.S.cur===CR.net.me||CR.S.over',timeout=8000)
        if pg.evaluate('CR.S.over'): break
        legal=pg.evaluate('[...Array(CR.S.R*CR.S.C).keys()].filter(i=>CR.Engine.legal(CR.S,i))')
        due=pg.evaluate('CR.S.timer.some(t=>t===1)'); decays+=due
        if due and blink is None: blink=all(q.locator('#glow .gc.due').count()>0 and q.locator('.cell[data-t]').count()==0 for q in pgs)
        n=pg.evaluate('CR.S.moves'); pg.locator('.cell').nth(random.choice(legal)).click()
        for q in pgs: q.wait_for_function('CR.S.moves>%d'%n,timeout=15000)
        A.wait_for_timeout(100)
        h=[q.evaluate('CR.Engine.hash(CR.S)') for q in pgs]
        if h[0]!=h[1]: check(False,'clients differ at turn %d'%turn)
    check(decays>0,'played %d turns with a timer running out, clients matched after every turn'%decays)
    check(blink,'on a cell\u2019s last turn its glow blinks on both screens, with no number')
    check([p.errs for p in pgs]==[[],[]],'no page errors')
    br.close()
