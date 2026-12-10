"""Regression tests for the review findings: stale intents, fast 'Back to lobby', restart during reconnect grace."""
import os,json,sys,random
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
bad=[]
def ok(l,c):
    print(('OK  ' if c else 'BAD ')+l)
    if not c: bad.append(l)
def mk(ctx,name,speed=0.6):
    pg=ctx.new_page();pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,speed:%s,haptics:false,name:%s,menu:'classic'}));window.CR_AWAY_MS=2500;"%(speed,json.dumps(name)))
    pg.goto(B,wait_until='load');return pg
def host(pg,fr):
    pg.click('#sMode button[data-v="friends"]');pg.click('#sWhere button[data-v="online"]');pg.click('#sRole button[data-v="host"]')
    pg.click('#bStart');pg.wait_for_selector('#lbCode b');return pg.inner_text('#lbCode b')
def join(pg,code):
    pg.click('#sMode button[data-v="friends"]');pg.click('#sWhere button[data-v="online"]');pg.click('#sRole button[data-v="join"]');pg.fill('#code',code);pg.click('#bJoin');pg.wait_for_selector('#lobby:not(.hide)',timeout=6000)
def start(pgs):
    pgs[0].wait_for_timeout(500)
    for pg in pgs[1:]: pg.click('#bReady')   # guests ready up, then the host starts
    pgs[0].click('#bGo')
    for pg in pgs: pg.wait_for_function('CR.net.on',timeout=8000)
    pgs[0].wait_for_timeout(500)
with sync_playwright() as p:
    br=p.chromium.launch();ctx=br.new_context(viewport={'width':420,'height':800});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    # ---- 1. a stale retry of a move intent must be discarded ----
    A=mk(ctx,'Ann');Bp=mk(ctx,'Bob');code=host(A,1);join(Bp,code);start([A,Bp])
    A.locator('.cell').nth(0).click();A.wait_for_function('CR.S.cur===1&&!CR.busy',timeout=5000);Bp.wait_for_function('CR.S.cur===1&&!CR.busy',timeout=5000)
    q=Bp.evaluate("CR.S.moves");Bp.locator('.cell').nth(39).click()
    A.wait_for_function('CR.S.cur===0&&!CR.busy',timeout=5000)
    A.locator('.cell').nth(1).click();A.wait_for_function('CR.S.cur===1&&!CR.busy',timeout=5000);Bp.wait_for_function('CR.S.cur===1&&!CR.busy',timeout=5000)
    before=A.evaluate("CR.S.moves")
    Bp.evaluate("CR.net.conn.send({t:'move',i:38,q:%d})"%q)   # the duplicate of an old tap, arriving late
    A.wait_for_timeout(1500)
    ok('stale intent ignored (host move count unchanged)',A.evaluate("CR.S.moves")==before and Bp.evaluate("CR.S.moves")==before)
    Bp.locator('.cell').nth(38).click();A.wait_for_function('CR.S.moves==%d'%(before+1),timeout=5000)
    ok('fresh intent still accepted',True)
    A.close();Bp.close()
    # ---- 2. fast guest presses Back to lobby while a slow host is still animating ----
    A=mk(ctx,'Ann',speed=1.6);Bp=mk(ctx,'Bob',speed=0.6);code=host(A,1);join(Bp,code);start([A,Bp])
    random.seed(11)
    for step in range(400):
        if Bp.evaluate("CR.S.over"):break
        for pg in (A,Bp):
            st=pg.evaluate("[CR.S.cur===CR.net.me&&!CR.S.over&&!CR.busy,[...Array(CR.S.R*CR.S.C).keys()].filter(i=>CR.Engine.legal(CR.S,i))]")
            if st[0] and st[1]: pg.locator('.cell').nth(random.choice(st[1])).click(timeout=2000);pg.wait_for_timeout(60)
        Bp.wait_for_timeout(60)
    Bp.wait_for_function('CR.S.over',timeout=15000)
    Bp.evaluate("document.getElementById('bAgain').click()")   # the instant the guest sees it end
    hb=A.evaluate("CR.busy")
    A.wait_for_timeout(3500)
    print('host was still animating when guest pressed:',hb)
    ok('both reach the lobby',A.locator('#lobby').is_visible() and Bp.locator('#lobby').is_visible())
    ok('guest not stranded on the waiting text','going to the lobby' not in Bp.inner_text('#status').lower() or Bp.locator('#lobby').is_visible())
    A.close();Bp.close()
    # ---- 3. restart during a reconnect grace period leaves no ghost seat ----
    A=mk(ctx,'Ann');Bp=mk(ctx,'Bob');Cp=mk(ctx,'Cy');code=host(A,2);join(Bp,code);join(Cp,code);start([A,Bp,Cp])
    Bp.evaluate("CR.net.peer.destroy();CR.net.conn.close();CR.net.conn=null;CR.net.started=false")  # B vanishes, no retry
    A.wait_for_timeout(500);ok('host sees B away',A.evaluate("CR.net.away")==1)
    A.click('#bRestart');A.click('#bAskYes');A.wait_for_timeout(300)
    A.wait_for_timeout(3500)   # long enough for the old away-timer to have fired
    ok('every remaining seat has an open connection',A.evaluate("CR.net.conns.every(c=>c.open)"))
    ok('lobby roster matches connections',A.evaluate("CR.net.lob.h===CR.net.conns.length+1")and A.evaluate("CR.net.conns.length")==1)
    ok('remaining guest sees the same roster',Cp.evaluate("CR.net.lob.h")==2)
    ok('no start-now/ready ghosts: seat list has 2 present',A.locator('#lbSeats li:not(.empty)').count()==2)
    ok('no page errors',not any(pg.errs for pg in (A,Bp,Cp)))
    br.close()
if bad:
    print('FAILED:',bad);sys.exit(1)
print('all review checks passed')
