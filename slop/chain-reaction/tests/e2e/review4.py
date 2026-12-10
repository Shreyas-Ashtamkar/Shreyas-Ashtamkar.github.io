"""Fourth review: invite relay URL restored for its own room (P6), Forget drops TURN entries but a live room keeps its ICE list (P12), a late clipboard failure never replaces a waiting prompt (P16)."""
import os,json,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
bad=[]
def ok(l,c):
    print(('OK  ' if c else 'BAD ')+l)
    if not c: bad.append(l)
def mk(ctx,name,extra=''):
    pg=ctx.new_page();pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cr-settings',JSON.stringify(Object.assign({sound:false,haptics:false,name:%s,menu:'classic'},%s)));window.CR_AWAY_MS=2500;"%(json.dumps(name),extra or '{}'))
    pg.goto(B,wait_until='load');return pg
def host(pg):
    pg.click('#sMode button[data-v="friends"]');pg.click('#sWhere button[data-v="online"]');pg.click('#sRole button[data-v="host"]')
    pg.click('#bStart');pg.wait_for_selector('#lbCode b');return pg.inner_text('#lbCode b')
def join(pg,code):
    pg.click('#sMode button[data-v="friends"]');pg.click('#sWhere button[data-v="online"]');pg.click('#sRole button[data-v="join"]');pg.fill('#code',code);pg.click('#bJoin');pg.wait_for_selector('#lobby:not(.hide)',timeout=6000)
def retype(pg,code):
    pg.click('#lbCodeV');pg.keyboard.press('Control+A');pg.keyboard.type(code)
ICE='[{"urls":"turn:x.test","username":"a","credential":"zz"},{"urls":["stun:s.test","turn:y.test"],"username":"b","credential":"yy"},{"urls":"stun:z.test"}]'
urls=lambda l:[u for s in l for u in ([s['urls']] if isinstance(s.get('urls'),str) else s.get('urls',[]))]
with sync_playwright() as p:
    br=p.chromium.launch();ctx=br.new_context(viewport={'width':420,'height':800});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=B.rstrip('/'))
    # ---- P6: back in the invite's own room after another room, the address bar gets its relay back ----
    I=ctx.new_page();I.errs=[];I.on('pageerror',lambda e:I.errs.append(str(e)))
    I.add_init_script("if(location.protocol.startsWith('http')&&!sessionStorage.i){sessionStorage.i=1;localStorage.setItem('cr-settings',JSON.stringify({sound:false,haptics:false,name:'Ivy',menu:'classic'}));localStorage.setItem('cr-relaypw',JSON.stringify({'turn:r.test|u':'pw'}))}")
    I.goto(B+'?relay=r.test&user=u#ROOMA',wait_until='load');I.wait_for_timeout(300)
    I.evaluate("document.getElementById('code').value='ROOMB';document.getElementById('bJoin').click()");I.wait_for_timeout(600)
    ok('other room: the address bar drops the relay',I.evaluate("location.search")=='' and I.evaluate("location.hash")=='#ROOMB')
    I.evaluate("document.getElementById('code').value='ROOMA';document.getElementById('bJoin').click()");I.wait_for_timeout(600)
    ok('back in the invite\'s room: it uses the relay',any('r.test' in str(s.get('urls')) and s.get('credential')=='pw' for s in I.evaluate("window.__ice.config.iceServers")))
    ok('...and the address bar has the relay again (a refresh keeps it)',I.evaluate("location.search")=='?relay=r.test&user=u' and I.evaluate("location.hash")=='#ROOMA')
    I.reload(wait_until='load');I.wait_for_timeout(300)
    ok('after a refresh the invite still names its relay',I.evaluate("location.search")=='?relay=r.test&user=u')
    # ---- P12: Forget drops credential-dependent entries; a live room keeps the list it opened with ----
    H=mk(ctx,'Hal',json.dumps({'turn':ICE}));hc=host(H);H.wait_for_function('!!CR.net.peer&&!CR.net.boot',timeout=6000)
    H.evaluate("CR.openSettings()");H.click('#bForgetRelay');H.wait_for_timeout(100)
    t=json.loads(H.evaluate("JSON.parse(localStorage.getItem('cr-settings')).turn"))
    ok('Forget removes the TURN entries entirely (no credential-less TURN left)',not any(u.startswith('turn') for u in urls(t)) and 'zz' not in json.dumps(t) and 'yy' not in json.dumps(t))
    ok('...and keeps the STUN ones',sorted(urls(t))==['stun:s.test','stun:z.test'] and all('credential' not in s and 'username' not in s for s in t))
    ok('...so the stored config is a valid ICE config',H.evaluate("(()=>{try{new RTCPeerConnection({iceServers:JSON.parse(CR.settings.turn)});return true;}catch(e){return false;}})()"))
    ok('the Advanced box shows the stripped list',json.loads(H.input_value('#tTurn'))==t)
    live=H.evaluate("CR.iceOpts().then(o=>o.config.iceServers)")
    ok('the open room keeps its full ICE list',any(s.get('credential')=='zz' for s in live))
    H.click('#bSetDone')
    retype(H,'ROOMC');H.click('#bCodeSave');H.wait_for_function("CR.net.code==='ROOMC'&&!CR.net.boot&&!!CR.net.peer",timeout=6000)
    nw=H.evaluate("window.__ice.config.iceServers")
    ok('the reopened room uses the stripped list (no TURN, no throw)',not any(u.startswith('turn:x') or u.startswith('turn:y') for u in urls(nw)) and 'stun:s.test' in urls(nw))
    # object / single-entry shapes
    H.evaluate("CR.openSettings()")
    for raw,exp in [('{"iceServers":[{"urls":"turn:q.test","username":"a","credential":"c"},{"urls":"stun:k.test"}]}',{'iceServers':[{'urls':'stun:k.test'}]}),
                    ('{"urls":"turns:q.test","username":"a","credential":"c"}',''),
                    ('[{"urls":"turn:q.test","username":"a","credential":"c"}]','')]:
        H.evaluate("r=>{const e=document.getElementById('tTurn');e.value=r;e.dispatchEvent(new Event('input'));}",raw);H.click('#bForgetRelay');H.wait_for_timeout(60)
        got=H.evaluate("CR.settings.turn");got=json.loads(got) if got else ''
        ok('Forget handles '+raw[:28]+'…',got==exp)
    H.click('#bSetDone')
    # ---- P16: a late clipboard failure must not replace a waiting prompt ----
    Q=mk(ctx,'Quin');qc=host(Q);G=mk(ctx,'Gus');join(G,qc);Q.wait_for_timeout(300)
    Q.evaluate("navigator.clipboard.writeText=()=>new Promise((_,rej)=>setTimeout(()=>rej(new Error('no')),500));document.execCommand=()=>false")
    Q.click('#bCopy');retype(Q,'NEWCODE');Q.click('#bCodeSave');Q.wait_for_selector('#ask:not(.hide)')
    Q.wait_for_timeout(1800)
    ok('the change-code prompt is still the one showing',Q.inner_text('#askT').lower()=='change the room code?' and Q.locator('#askB .copyBox').count()==0)
    ok('...and the failure was reported another way','copy' in Q.inner_text('#toast').lower())
    Q.click('#bAskNo');Q.wait_for_timeout(100)
    ok('Keep puts the old code back',Q.inner_text('#lbCodeV')==qc and Q.evaluate("CR.net.code")==qc)
    Q.click('#lbCodeV');Q.keyboard.type('X');Q.evaluate("document.activeElement.blur()");Q.wait_for_timeout(60)
    ok('...and the field is not stuck: blur reverts a draft again',Q.inner_text('#lbCodeV')==qc)
    Q.click('#bCopy');Q.wait_for_selector('#ask:not(.hide)');Q.wait_for_timeout(100)
    ok('with no prompt open, a failed copy still offers the link by hand',Q.locator('#askB .copyBox').count()==1)
    Q.click('#bAskYes')
    Q.click('#bCopy');retype(Q,'NEWCODE');Q.click('#bCodeSave');Q.wait_for_selector('#ask:not(.hide)');Q.wait_for_timeout(1800)
    Q.click('#bAskYes');Q.wait_for_function("CR.net.code==='NEWCODE'&&!CR.net.boot",timeout=6000)
    ok('Change still works after a late failure',Q.inner_text('#lbCodeV')=='NEWCODE')
    errs=[e for pg in [I,H,Q,G] for e in getattr(pg,'errs',[]) if 'Failed to load resource' not in e]
    ok('no page errors on any page',not errs)
    br.close()
print('all review4 checks passed' if not bad else 'FAILED: '+'; '.join(bad))
sys.exit(1 if bad else 0)
