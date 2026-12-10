"""Third review: signalling loss mid-game, relay lifecycle, room-code keyboard, Escape cleanup, invite scoping, heat setting online, honest copy."""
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
    ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=B.rstrip('/'))
    ice=lambda pg:pg.evaluate("(window.__ice&&window.__ice.config&&window.__ice.config.iceServers)||[]")
    # ---- P0: host loses the signalling server mid-game: guests keep playing ----
    A=mk(ctx,'Ann');Bp=mk(ctx,'Bob');code=host(A,1);join(Bp,code);start([A,Bp])
    A.evaluate("CR.net.peer.disconnect()");A.wait_for_timeout(800)
    ok('signalling loss mid-game: guest stays in the game',Bp.evaluate("CR.net.on&&CR.net.started")and not Bp.locator('#lobby').is_visible())
    ok('...and the host too',A.evaluate("CR.net.on")and not A.locator('#lobby').is_visible())
    A.wait_for_function("!CR.net.sigLost",timeout=6000)
    ok('after the reconnect, still in the game',Bp.evaluate("CR.net.on")and not Bp.locator('#lobby').is_visible())
    # ---- P7: heat setting during an online game says when it applies ----
    A.evaluate("CR.openSettings()");A.click('#sRings button[data-v="on"]');A.wait_for_timeout(100)
    ok('host: heat change says it applies next game','next game' in A.inner_text('#toast').lower())
    A.click('#bSetDone')
    Bp.evaluate("CR.openSettings()");Bp.click('#sRings button[data-v="off"]');Bp.wait_for_timeout(100)
    ok('guest: told the host decides','host decides' in Bp.inner_text('#toast').lower())
    Bp.click('#bSetDone')
    # ---- P9: the in-game room link copies for real ----
    A.click('#room');A.wait_for_timeout(300)
    ok('in-game room button copies the invite',A.evaluate("navigator.clipboard.readText()").endswith('#'+code)and 'copied' in A.inner_text('#room').lower())
    A.close();Bp.close()
    # ---- P1/P3: the open room keeps its relay; Forget clears every stored password ----
    H=ctx.new_page();H.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,haptics:false,name:'Hal',menu:'classic',relayUrl:'old.test',relayUser:'hal',relayPass:'pw1'}))")
    H.goto(B,wait_until='load');hc=host(H,1);H.wait_for_function('!!CR.net.peer&&!CR.net.boot',timeout=6000)
    H.evaluate("CR.openSettings()");H.fill('#tRelayUrl','new.test');H.wait_for_timeout(100)
    ok('editing the relay while hosting: told it applies on reopen','reopen' in H.inner_text('#toast').lower())
    H.click('#bSetDone');H.wait_for_timeout(100);H.click('#bCopy');H.wait_for_timeout(300);link=H.evaluate("navigator.clipboard.readText()")
    ok('invite still names the relay the room opened with','old.test' in link and 'new.test' not in link)
    H.evaluate("CR.openSettings()");H.click('#bForgetRelay');H.wait_for_timeout(100)
    ok('Forget also clears your own saved relay password',H.evaluate("JSON.parse(localStorage.getItem('cr-settings')).relayPass")=='' and H.input_value('#tRelayPass')=='')
    ok('...but the open room keeps working with it',H.evaluate("CR.net.relay.pass")=='pw1')
    H.click('#bSetDone')
    # ---- P4: Tab from the code to Save keeps the draft; Enter on Save applies it ----
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('TABSAVE');H.keyboard.press('Tab');H.wait_for_timeout(100)
    ok('Tab onto Save keeps the typed code',H.inner_text('#lbCodeV')=='TABSAVE' and H.evaluate("document.activeElement.id")=='bCodeSave' and H.locator('#bCodeSave').is_visible())
    H.keyboard.press('Enter');    H.wait_for_function("CR.net.code==='TABSAVE'&&!CR.net.boot",timeout=6000)
    ok('Enter on Save applies it',H.inner_text('#lbCodeV')=='TABSAVE')
    # ---- P5: Escape on the change-code prompt cleans up like Keep ----
    G=mk(ctx,'Gus');join(G,'TABSAVE');H.wait_for_timeout(300)
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('ESCME');H.click('#bCodeSave');H.wait_for_selector('#ask:not(.hide)')
    H.keyboard.press('Escape');H.wait_for_timeout(100)
    ok('Escape on the prompt puts the old code back',H.inner_text('#lbCodeV')=='TABSAVE' and H.evaluate("CR.net.code")=='TABSAVE')
    H.click('#lbCodeV');H.keyboard.type('X');H.evaluate("document.activeElement.blur()");H.wait_for_timeout(50)
    ok('...and leaves no stuck prompt state (blur reverts again)',H.inner_text('#lbCodeV')=='TABSAVE')
    G.close()
    # ---- P6: an invite's relay only applies to the room it names ----
    I=ctx.new_page();I.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,haptics:false,name:'Ivy',menu:'classic'}))")
    I.goto(B+'?relay=r.test&user=u#TABSAVE',wait_until='load');I.wait_for_timeout(400)
    I.goto(B+'?relay=r.test&user=u',wait_until='load');I.wait_for_timeout(400)   # same link, but they join a different room by hand
    I.evaluate("localStorage.setItem('cr-relaypw','{}')")
    I.goto(B+'?relay=r.test&user=u#OTHER1',wait_until='load');I.wait_for_timeout(300)
    if I.locator('#relayAsk').is_visible(): I.click('#bRaSkip')
    I.wait_for_timeout(300)
    I.evaluate("CR.openSettings&&0");I.fill('#code','TABSAVE') if I.locator('#code').is_visible() else None
    I.evaluate("document.getElementById('bJoin').click()");I.wait_for_timeout(500)
    ok('a different room than the invite names: no relay popup, no relay',not I.locator('#relayAsk').is_visible() and not any('r.test' in str(s.get('urls')) for s in ice(I)))
    errs=[e for pg in [H,I] for e in getattr(pg,'errs',[])]
    ok('no page errors',not errs)
    br.close()
print('all review3 checks passed' if not bad else 'FAILED: '+'; '.join(bad))
sys.exit(1 if bad else 0)
