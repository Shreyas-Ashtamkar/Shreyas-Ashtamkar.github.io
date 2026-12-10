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
    A.evaluate("window.CR_SIG_MS=20;window.__sigDown=true;CR.net.peer.disconnect()")
    A.wait_for_function("CR.net.sigLost>7",timeout=8000)
    ok('long signalling outage mid-game: the game keeps going for everyone',A.evaluate("CR.net.on&&CR.net.started&&!CR.net.down")and Bp.evaluate("CR.net.on")and not Bp.locator('#lobby').is_visible())
    A.evaluate("window.__sigDown=false");A.wait_for_function("!CR.net.sigLost",timeout=8000)
    ok('...and the room server comes back on its own',A.evaluate("CR.net.on"))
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
    # ---- P1/P3: the open room keeps its relay; Forget clears every stored password ----
    H=ctx.new_page();H.errs=[];H.on('pageerror',lambda e:H.errs.append(str(e)));H.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,haptics:false,name:'Hal',menu:'classic',relayUrl:'old.test',relayUser:'hal',relayPass:'pw1'}))")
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
    G0=mk(ctx,'Gus0');join(G0,'TABSAVE');H.wait_for_timeout(300)
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('ESCME');H.click('#bCodeSave');H.wait_for_selector('#ask:not(.hide)')
    H.keyboard.press('Escape');H.wait_for_timeout(100)
    ok('Escape on the prompt puts the old code back',H.inner_text('#lbCodeV')=='TABSAVE' and H.evaluate("CR.net.code")=='TABSAVE')
    H.click('#lbCodeV');H.keyboard.type('X');H.evaluate("document.activeElement.blur()");H.wait_for_timeout(50)
    ok('...and leaves no stuck prompt state (blur reverts again)',H.inner_text('#lbCodeV')=='TABSAVE')
    G0.close()
    # ---- P4 (lobby refresh): a guest's update must not wipe the draft while Save has focus, or while the prompt is open ----
    G=mk(ctx,'Gus');join(G,'TABSAVE');H.wait_for_timeout(300)
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('DRAFTA');H.keyboard.press('Tab')
    G.click('#bReady');H.wait_for_timeout(300)
    ok('lobby update keeps the draft while Save has focus',H.inner_text('#lbCodeV')=='DRAFTA')
    H.keyboard.press('Enter');H.wait_for_selector('#ask:not(.hide)')
    G.click('#bReady');H.wait_for_timeout(300)
    ok('...and while the change-code prompt is open',H.inner_text('#lbCodeV')=='DRAFTA')
    H.keyboard.press('Escape');H.wait_for_timeout(100)
    ok('Escape on the prompt = Keep (old code back)',H.inner_text('#lbCodeV')=='TABSAVE' and H.evaluate("CR.net.code")=='TABSAVE')
    # ---- P13: the relay notice shows again for a newly opened room ----
    H.evaluate("CR.openSettings()");H.fill('#tRelayUrl','again.test');H.wait_for_timeout(100);H.click('#bSetDone')
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('ROOMB');H.click('#bCodeSave');H.wait_for_selector('#ask:not(.hide)');H.click('#bAskYes')
    H.wait_for_function("CR.net.code==='ROOMB'&&!CR.net.boot&&!!CR.net.peer",timeout=6000)
    ok('host URL carries no relay query',H.evaluate("location.search")=='' and H.evaluate("location.hash")=='#ROOMB')
    H.evaluate("CR.openSettings()");H.fill('#tRelayUrl','third.test');H.wait_for_timeout(100)
    ok('relay notice shows again for the reopened room','reopen' in H.inner_text('#toast').lower())
    # ---- P12: Forget also strips credentials from the advanced ICE JSON ----
    H.evaluate('''(e=>{e.value='[{"urls":"turn:x.test","username":"a","credential":"zz"}]';e.dispatchEvent(new Event('input'));})(document.getElementById('tTurn'))''');H.click('#bForgetRelay');H.wait_for_timeout(100)
    t=H.evaluate("JSON.parse(localStorage.getItem('cr-settings')).turn")
    ok('Forget drops the credential-bearing TURN entry from the ICE JSON','zz' not in t and 'x.test' not in t)
    H.click('#bSetDone')
    # ---- P10: clipboard blocked: the link is shown selected in a dialog ----
    H.evaluate("navigator.clipboard.writeText=()=>Promise.reject(new Error('no'));document.execCommand=()=>false");H.click('#bCopy');H.wait_for_selector('#ask:not(.hide)');H.wait_for_timeout(150)
    ok('blocked clipboard: link shown selected to copy by hand',H.evaluate("(i=>i&&i.value.endsWith('#ROOMB')&&document.activeElement===i&&i.selectionEnd-i.selectionStart===i.value.length)(document.querySelector('#askB .copyBox'))"))
    H.click('#bAskYes')
    # ---- P6/P14: an invite's relay applies only to the room it names (with the password saved, so nothing is skipped) ----
    I=ctx.new_page();I.errs=[];I.on('pageerror',lambda e:I.errs.append(str(e)))
    I.add_init_script("if(location.protocol.startsWith('http')&&!sessionStorage.i){sessionStorage.i=1;localStorage.setItem('cr-settings',JSON.stringify({sound:false,haptics:false,name:'Ivy',menu:'classic'}));localStorage.setItem('cr-relaypw',JSON.stringify({'turn:r.test|u':'pw'}))}")
    I.goto(B+'?relay=r.test&user=u#ROOMA',wait_until='load');I.wait_for_timeout(400)
    I.evaluate("document.getElementById('code').value='ROOMB';document.getElementById('bJoin').click()");I.wait_for_timeout(600)
    ok('other room: no relay popup, no relay in ICE',not I.locator('#relayAsk').is_visible() and not any('r.test' in str(s.get('urls')) for s in ice(I)))
    ok('other room: the address bar drops the relay',I.evaluate("location.search")=='')
    I.goto('about:blank');I.goto(B+'?relay=r.test&user=u#ROOMA',wait_until='load');I.wait_for_timeout(300)
    I.evaluate("document.getElementById('code').value='ROOMA';document.getElementById('bJoin').click()");I.wait_for_timeout(600)
    ok('control: the invite\'s own room does use the relay',any('r.test' in str(s.get('urls')) and s.get('credential')=='pw' for s in ice(I)))
    # ---- P11: the password prompt can be cancelled ----
    I.evaluate("localStorage.setItem('cr-relaypw','{}')");I.goto('about:blank');I.goto(B+'?relay=r.test&user=u#ROOMA',wait_until='load');I.wait_for_timeout(300)
    I.evaluate("document.getElementById('code').value='ROOMA';document.getElementById('bJoin').click()");I.wait_for_selector('#relayAsk:not(.hide)')
    I.keyboard.press('Escape');I.wait_for_timeout(300)
    ok('Escape cancels the password prompt and does not join',not I.locator('#relayAsk').is_visible() and I.evaluate("CR.net.peer")==None)
    I.evaluate("document.getElementById('bJoin').click()");    I.wait_for_selector('#relayAsk:not(.hide)');I.click('#bRaCancel');I.wait_for_timeout(300)
    ok('Cancel does the same, and the prompt comes back next time',not I.locator('#relayAsk').is_visible() and I.evaluate("CR.net.peer")==None)
    errs=[e for pg in [A,Bp,H,G0,G,I] for e in getattr(pg,'errs',[]) if 'Failed to load resource' not in e]
    ok('no page errors on any page',not errs)
    br.close()
print('all review3 checks passed' if not bad else 'FAILED: '+'; '.join(bad))
sys.exit(1 if bad else 0)
