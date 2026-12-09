import os,tempfile
import json,random
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def mk(ctx,name):
    pg=ctx.new_page(); pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,speed:0.6,haptics:false,name:%s,menu:'classic'}));window.CR_AWAY_MS=60000;window.CR_HB_MS=1800;"%json.dumps(name))
    pg.goto(B,wait_until='load'); return pg
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':420,'height':800});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    A=mk(ctx,'Ann'); Bp=mk(ctx,'Bob')
    A.click('#sMode button[data-v="friends"]'); A.click('#sWhere button[data-v="online"]'); A.click('#sRole button[data-v="host"]'); A.click('#bStart'); A.wait_for_selector('#lbCode b')
    code=A.inner_text('#lbCode b'); Bp.click('#sMode button[data-v="friends"]'); Bp.click('#sWhere button[data-v="online"]'); Bp.click('#sRole button[data-v="join"]'); Bp.fill('#code',code); Bp.click('#bJoin'); A.wait_for_timeout(900)
    Bp.click('#bReady');A.click('#bGo'); A.wait_for_function('CR.net.on',timeout=6000); Bp.wait_for_function('CR.net.on',timeout=6000); A.wait_for_timeout(500)
    print('names',A.evaluate("CR.net.names"),Bp.evaluate("CR.net.names"),'grid',A.evaluate("[CR.S.R,CR.S.C]"),Bp.evaluate("[CR.S.R,CR.S.C]"))
    ok=lambda c,m:print(('OK  ' if c else 'FAIL ')+m) or (c or exit(1))
    H=lambda pg:pg.evaluate('CR.Engine.hash(CR.S)')
    def wait_turn(pg):
        pg.wait_for_function('CR.S.cur===CR.net.me&&!CR.busy',timeout=8000)
    # 1. optimistic: with 700 ms one-way latency the mover sees their own orb at once
    for pg in (A,Bp): pg.evaluate("window.__lat=700")
    wait_turn(A); A.locator('.cell').nth(0).click()
    wait_turn(Bp)   # Bob has to wait for the host's event; latency makes this slow, that is fine
    t0=Bp.evaluate("Date.now()"); Bp.locator('.cell').nth(39).click(); Bp.wait_for_timeout(120)
    local=Bp.evaluate("CR.S.cnt[39]"); hostSees=A.evaluate("CR.S.cnt[39]")
    ok(local==1 and hostSees==0,'guest sees own orb immediately (local %s, host still %s)'%(local,hostSees))
    Bp.wait_for_timeout(3500)
    ok(H(A)==H(Bp) and A.evaluate("CR.S.moves")==Bp.evaluate("CR.S.moves"),'host and guest agree after the ack')
    ok(Bp.evaluate("CR.net.opt")is None,'optimistic marker cleared by the host event')
    for pg in (A,Bp): pg.evaluate("window.__lat=0")
    # 2. rejection: host disagrees about the cell => guest rolls back to the host snapshot
    wait_turn(A); A.locator('.cell').nth(1).click(); wait_turn(Bp)
    A.evaluate("CR.S.own[20]=0;CR.S.cnt[20]=1;0")   # only the host has this orb
    r0=A.evaluate("(window.__cnt&&window.__cnt.state)||0")
    Bp.locator('.cell').nth(20).click(); Bp.wait_for_timeout(1800)
    ok(Bp.evaluate("CR.net.opt")is None,'rejected move clears the marker')
    ok(H(A)==H(Bp),'guest rolled back to the host state after a rejection')
    ok(Bp.evaluate("CR.S.cnt[20]")==1 and Bp.evaluate("CR.S.own[20]")==0,'guest now shows the host board')
    # 3. heartbeat: a guest that stops answering on its turn is marked away, and comes back when it answers again
    A.evaluate("CR.S.cur"); 
    if A.evaluate("CR.S.cur")!=Bp.evaluate("CR.net.me"):
        wait_turn(A); A.locator('.cell').nth(2).click(); wait_turn(Bp)
    Bp.evaluate("window.__cs=CR.net.conn.send.bind(CR.net.conn);CR.net.conn.send=m=>m.t==='pong'?undefined:window.__cs(m);0")
    A.wait_for_function("CR.net.away===1",timeout=9000)
    ok(True,'silent guest is marked away on its turn')
    Bp.evaluate("CR.net.conn.send=window.__cs;0")
    A.wait_for_function("CR.net.away===null",timeout=6000)
    ok(True,'guest answers again => away cleared')
    ok(H(A)==H(Bp),'still in sync')
    ok(A.evaluate("CR.S.over")==False,'game not abandoned')
    # 3b. an optimistic winning move the host rejects: no win screen, no stats, board rolls back
    if A.evaluate("CR.S.cur")!=Bp.evaluate("CR.net.me"):
        wait_turn(A); A.locator('.cell').nth(3).click()
    wait_turn(Bp)
    setup='''(hostOwnsTarget)=>{const S=CR.S;S.cnt.fill(0);S.own.fill(-1);S.moved.fill(true);
      S.cnt[0]=1;S.own[0]=0;            // red's last orb, in the corner
      S.cnt[1]=2;S.own[1]=1;            // blue, one tap from bursting into it (edge cell, cap 3)
      if(hostOwnsTarget){S.own[1]=0;}   // the host thinks that cell is red's: blue's tap is illegal there
      S.cur=1;CR.Engine.refresh(S);0}'''
    A.evaluate(setup,True); Bp.evaluate(setup,False)
    Bp.evaluate("localStorage.removeItem('cr-stats');0")
    Bp.evaluate("window.__winSeen=false;window.__mo=new MutationObserver(()=>{if(!document.getElementById('win').classList.contains('hide'))window.__winSeen=true;});__mo.observe(document.getElementById('win'),{attributes:true});0")
    # the host holds chosen message types until we release them, so the order of events is ours to pick, not the network's
    hold="""(types)=>{const c=CR.net.conns[0];if(!c.__o){c.__o=c.send.bind(c);}window.__held=[];window.__hold=new Set(types);
      c.send=m=>{if(window.__hold.has(m.t)){window.__held.push(m);return;}return c.__o(m);};0}"""
    release="""()=>{const c=CR.net.conns[0];window.__hold=new Set();const h=window.__held;window.__held=[];h.forEach(m=>c.__o(m));return h.map(m=>m.t);}"""
    # (a) verdict held: the local chain ends in a win, but the result waits for the host
    A.evaluate(hold,['rej','state'])
    Bp.locator('.cell').nth(1).click(); Bp.wait_for_timeout(900)
    ok(Bp.evaluate("CR.S.over") and Bp.evaluate("!!(CR.net.opt&&CR.net.opt.fin)") and not Bp.evaluate("__winSeen"),'optimistic win plays out locally, result held back')
    ok(A.evaluate(release)[:1]==['rej'],'host rejected the move')
    Bp.wait_for_timeout(1500)
    ok(not Bp.evaluate("__winSeen"),'win screen never appeared')
    ok(not Bp.evaluate("CR.S.over") and not Bp.locator('#win').is_visible(),'host rejected it: guest is back in the game')
    ok(Bp.evaluate("localStorage.getItem('cr-stats')") in (None,'{}'),'no win recorded for a rejected move')
    ok(H(A)==H(Bp),'guest board matches the host again')
    if A.evaluate("CR.S.cur")!=Bp.evaluate("CR.net.me"):
        wait_turn(A); A.locator('.cell').nth(3).click()
    wait_turn(Bp)
    A.evaluate(setup,True); Bp.evaluate(setup,False); Bp.evaluate("localStorage.removeItem('cr-stats');window.__winSeen=false;0")
    A.evaluate(hold,['state'])      # the rejection goes straight through, the snapshot waits
    Bp.locator('.cell').nth(1).click(); Bp.wait_for_timeout(1200)
    ok(Bp.evaluate("CR.net.rb") and not Bp.evaluate("__winSeen"),'rejected mid-animation: chain ends, still no result while the snapshot is pending')
    ok(Bp.evaluate("localStorage.getItem('cr-stats')") in (None,'{}'),'no win recorded before the snapshot')
    A.evaluate(release); Bp.wait_for_timeout(1200)
    ok(not Bp.evaluate("CR.net.rb") and not Bp.evaluate("CR.S.over") and H(A)==H(Bp) and not Bp.evaluate("__winSeen"),'snapshot lands: back in the game, boards match')
    # (c) the snapshot never comes: after CR_RB_MS the guest reconnects, and rejoining brings a fresh snapshot
    if A.evaluate("CR.S.cur")!=Bp.evaluate("CR.net.me"):
        wait_turn(A); A.locator('.cell').nth(3).click()
    wait_turn(Bp)
    A.evaluate(setup,True); Bp.evaluate(setup,False); Bp.evaluate("window.CR_RB_MS=1500;window.__winSeen=false;0")
    A.evaluate(hold,['state'])      # this connection never delivers a snapshot again
    Bp.locator('.cell').nth(1).click(); Bp.wait_for_timeout(600)
    ok(Bp.evaluate("CR.net.rb"),'rejected, snapshot withheld: rollback pending')
    Bp.wait_for_function("!CR.net.rb",timeout=12000)
    ok(H(A)==H(Bp) and not Bp.evaluate("CR.S.over") and not Bp.evaluate("__winSeen"),'no snapshot -> guest reconnects and recovers the host board')
    ok(A.evaluate("CR.net.conns.length")==1 and A.evaluate("CR.net.away") is None,'still one guest, not marked away')
    Bp.evaluate("delete window.CR_RB_MS;0")
    # 4. animation speed is locked while online
    ok(Bp.evaluate("[...document.querySelectorAll('#sSpeed button')].every(b=>b.disabled)"),'speed buttons disabled online')
    print('errors',[pg.errs for pg in (A,Bp)]); ok(not any(pg.errs for pg in (A,Bp)),'no page errors')
    print('all optimistic checks passed'); br.close()
