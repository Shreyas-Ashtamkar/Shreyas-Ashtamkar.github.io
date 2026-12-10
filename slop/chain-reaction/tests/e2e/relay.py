# Relay invites, join failures with Retry, and the host riding out a lost signalling server.
import os,sys,json
from playwright.sync_api import sync_playwright
B='http://localhost:8766/'
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
bad=[]
def ok(m,c):
    print(('OK  ' if c else 'BAD ')+m)
    if not c: bad.append(m)
vis=lambda pg,s:pg.locator(s).first.is_visible()
def ctx_(br):
    c=br.new_context(viewport={'width':390,'height':844});c.add_init_script("window.CR_BOT_MS=250")
    c.grant_permissions(['clipboard-read','clipboard-write'],origin=B.rstrip('/'))
    c.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'));return c
def mk(c,name,extra=None,url=B):
    pg=c.new_page();pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    st={'sound':False,'name':name};st.update(extra or {})
    pg.add_init_script("if(!sessionStorage.i){sessionStorage.i=1;localStorage.setItem('cr-settings',%s)}"%json.dumps(json.dumps(st)))
    pg.goto(url,wait_until='load');pg.wait_for_timeout(500);return pg
def host(pg):
    pg.click('.atom.mode[data-m=online]');pg.wait_for_timeout(400);pg.click('#atRole [data-role=host]')
    pg.wait_for_function("CR.net.isHost&&!CR.net.boot&&!!CR.net.peer",timeout=6000);return pg.inner_text('#lbCodeV')
def ice(pg): return pg.evaluate("(window.__ice&&window.__ice.config&&window.__ice.config.iceServers)||[]")
with sync_playwright() as p:
    br=p.chromium.launch();cA=ctx_(br)
    # --- the host's relay goes into the invite, without the password
    H=mk(cA,'Ann',{'relayUrl':'relay.test:3478','relayUser':'ann','relayPass':'s3cret'})
    code=host(H)
    ok('host uses its own relay',any(s.get('urls')=='turn:relay.test:3478' and s.get('credential')=='s3cret' for s in ice(H)))
    H.click('#bCopy');H.wait_for_timeout(300)
    link=H.evaluate("navigator.clipboard.readText()")
    ok('copy-link shows a toast','copied' in H.inner_text('#toast').lower() and H.evaluate("document.getElementById('toast').classList.contains('on')"))
    ok('invite carries the relay server and username',link.endswith('?relay=turn%3Arelay.test%3A3478&user=ann#'+code))
    ok('the password is never in the link','s3cret' not in link)
    # --- a guest on that link is asked for the password, then connects through the relay
    cB=cA;G=mk(cB,'Bob',url=link)   # one browser context: the mock links pages over BroadcastChannel;G.wait_for_timeout(400)
    ok('guest is asked for the relay password before connecting',vis(G,'#relayAsk') and 'relay.test' in G.inner_text('#raSrv') and G.evaluate("CR.net.peer")==None)
    G.fill('#raPw','s3cret');G.click('#bRaGo');G.wait_for_selector('#lobby',state='visible',timeout=6000)
    ok('guest joins through the relay',any(s.get('urls')=='turn:relay.test:3478' and s.get('username')=='ann' and s.get('credential')=='s3cret' for s in ice(G)))
    ok('password remembered on this device',G.evaluate("JSON.parse(localStorage.getItem('cr-relaypw'))['turn:relay.test:3478|ann']")=='s3cret')
    G2=mk(cB,'Cy',url=link);G2.wait_for_timeout(400)
    ok('next invite from the same relay: no popup',not vis(G2,'#relayAsk'))
    G2.wait_for_selector('#lobby',state='visible',timeout=6000);ok('...and it joins',H.locator('#lbSeats li').count()==3)
    G.click('#bCopy');G.wait_for_timeout(200)
    ok('a guest\'s copied link keeps the relay too',G.evaluate("navigator.clipboard.readText()").startswith(B+'?relay=turn%3Arelay.test'))
    # --- Skip: try without the relay
    H.evaluate("localStorage.removeItem('cr-relaypw')");K=mk(cA,'Kai',url=link);K.wait_for_timeout(300);K.click('#bRaSkip');K.wait_for_selector('#lobby',state='visible',timeout=6000)
    ok('Skip joins without the relay',not any('relay.test' in str(s.get('urls')) for s in ice(K)))
    # --- Forget clears saved passwords
    G2.evaluate("CR.openSettings()");G2.click('#bForgetRelay');G2.wait_for_timeout(200)
    ok('Forget saved relay passwords',G2.evaluate("localStorage.getItem('cr-relaypw')") in ('{}',None))
    G2.click('#bSetDone')
    # --- the host rides out a lost signalling server; new players can join again afterwards
    H.evaluate("CR.net.peer.disconnect()");H.wait_for_timeout(60)
    ok('host shows it is reconnecting, players stay','reconnecting' in H.inner_text('#lbMsg').lower() and H.locator('#lbSeats li').count()==4)
    H.wait_for_function("!CR.net.sigLost",timeout=6000)
    K.click('#bLeave');H.wait_for_timeout(500)   # room was full (4 people); make space
    D=mk(cA,'Dee',url=B+'#'+code);D.wait_for_selector('#lobby',state='visible',timeout=6000)
    ok('after reconnecting, a new player can join','DEE' in H.inner_text('#lbSeats').upper())
    # --- join failures say what went wrong and offer Retry with the same code
    E=mk(cA,'Eve')
    E.click('.atom.mode[data-m=online]');E.wait_for_timeout(400);E.click('#atRole [data-role=join]');E.wait_for_timeout(400);E.fill('#code','LATE7');E.click('#bJoinAt')
    E.wait_for_selector('#bRetry',timeout=6000)
    ok('room not found: says so, offers Retry','not found' in E.inner_text('#netmsg').lower() and 'LATE7' in E.inner_text('#netmsg'))
    L=mk(cA,'Lee');L.click('.atom.mode[data-m=online]');L.wait_for_timeout(400);L.click('#atRole [data-role=host]');L.wait_for_function("CR.net.isHost&&!CR.net.boot",timeout=5000)
    L.click('#lbCodeV');L.keyboard.press('Control+A');L.keyboard.type('LATE7');L.keyboard.press('Enter');L.wait_for_function("CR.net.code==='LATE7'&&!CR.net.boot&&!!CR.net.peer",timeout=6000)
    E.click('#bRetry');E.wait_for_selector('#lobby',state='visible',timeout=6000)
    ok('Retry with the same code joins once the room exists',E.evaluate("CR.net.code")=='LATE7')
    # --- rings online: off by default; the host's 'On' applies to everyone
    L.evaluate("CR.settings.rings='on'");E.click('#bReady');L.wait_for_timeout(300);L.click('#bGo')
    E.wait_for_function("CR.net.on",timeout=6000)
    ok('host switched rings on: the guest gets them too',E.evaluate("CR.net.rings")==True and L.evaluate("CR.net.rings")==True)
    F=mk(cA,'Fay');F.evaluate("window.__sigFail=1")
    F.click('.atom.mode[data-m=online]');F.wait_for_timeout(400);F.click('#atRole [data-role=join]');F.wait_for_timeout(400);F.fill('#code','ZZZ11');F.click('#bJoinAt')
    F.wait_for_selector('#bRetry',timeout=6000)
    ok('signalling server down: a different message','room server' in F.inner_text('#netmsg').lower() and 'not found' not in F.inner_text('#netmsg').lower())
    errs=[e for pg in (H,G,G2,K,D,E,L,F) for e in pg.errs]
    print('errors',errs);ok('no page errors',not errs)
    br.close()
if bad: print(len(bad),'relay checks FAILED',bad);sys.exit(1)
print('all relay checks passed')
