import os,tempfile
import json
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def mk(ctx,name):
    pg=ctx.new_page(); pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,speed:0.6,haptics:false,name:%s,menu:'classic'}));window.CR_AWAY_MS=1500;"%json.dumps(name))
    pg.goto(B,wait_until='load'); return pg
def H(pg): return pg.evaluate("CR.Engine.hash(CR.S)")
def moves(pg): return pg.evaluate("CR.S.moves")
def cur(pg): return pg.evaluate("CR.S.cur")
def wait_idle(pgs,ms=2500):
    for pg in pgs: pg.wait_for_function("CR.S.moves>=0",timeout=ms)
def click(pg,i): pg.locator('.cell').nth(i).click()
def settle(pgs,t=900):
    pgs[0].wait_for_timeout(t)
def check(label,pgs):
    hs=[H(p) for p in pgs]; ok=len(set(hs))==1
    print(('OK  ' if ok else 'BAD ')+label,hs,[moves(p) for p in pgs]); return ok

with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':420,'height':800});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    A=mk(ctx,'Ann'); Bp=mk(ctx,'Bob'); Cp=mk(ctx,'Cy')
    # ---- 3-player room ----
    A.click('#sMode button[data-v="friends"]'); A.click('#sWhere button[data-v="online"]'); A.click('#sRole button[data-v="host"]'); A.click('#bStart'); A.wait_for_selector('#lbCode b')
    code=A.inner_text('#lbCode b'); print('room',code, A.inner_text('#lbSeats').replace('\n',' | ')[:90])
    Bp.click('#sMode button[data-v="friends"]'); Bp.click('#sWhere button[data-v="online"]'); Bp.click('#sRole button[data-v="join"]'); Bp.fill('#code',code); Bp.click('#bJoin'); settle([A],700)
    print('lobby',A.inner_text('#lbSeats').replace('\n',' | ')[:110])
    Cp.click('#sMode button[data-v="friends"]'); Cp.click('#sWhere button[data-v="online"]'); Cp.click('#sRole button[data-v="join"]'); Cp.fill('#code',code); Cp.click('#bJoin'); settle([A],1200)
    pgs=[A,Bp,Cp]
    for pg in pgs[1:]: pg.click('#bReady')
    pgs[0].click('#bGo')
    for pg in pgs: pg.wait_for_function('CR.net.on',timeout=6000)
    settle(pgs,500)
    print('started',[p.evaluate("CR.net.on") for p in pgs],'me',[p.evaluate("CR.net.me") for p in pgs],'names',A.evaluate("CR.net.names"))
    # play a rotation of moves: p0 A, p1 B, p2 C ... with chain-causing repeats
    order=[(A,0),(Bp,41),(Cp,53),(A,0),(Bp,41),(Cp,53),(A,1),(Bp,40),(Cp,52),(A,0),(Bp,41),(Cp,52)]
    for pg,i in order:
        if cur(pg)!=pg.evaluate("CR.net.me"): 
            print('  skip, not turn',cur(pg)); continue
        click(pg,i); settle(pgs,700)
    settle(pgs,1500); check('after 3p moves',pgs)
    # ---- reaction ----
    Bp.locator('#reacts button').nth(3).click(); settle(pgs,300)
    print('react seen on A/C:',A.locator('.react').count(),Cp.locator('.react').count())
    # ---- desync repair: corrupt guest C, make next move ----
    Cp.evaluate("CR.S.cnt[30]=3;CR.S.own[30]=1")
    t=cur(A); mover={0:A,1:Bp,2:Cp}[t]; 
    free=[i for i in range(54) if mover.evaluate("CR.Engine.legal(CR.S,%d)"%i)][0]
    click(mover,free); settle(pgs,1800); check('after corruption + repair',pgs)
    # ---- reconnect: B drops its connection ----
    Bp.evaluate("CR.net.conn.close()"); settle(pgs,500)
    print('away on host',A.evaluate("CR.net.away"),'status',A.inner_text('#status'))
    settle(pgs,2500)
    print('B reconnected net.on',Bp.evaluate("CR.net.on"),'conn open',Bp.evaluate("!!CR.net.conn&&CR.net.conn.open"),'away now',A.evaluate("CR.net.away"))
    check('after reconnect',pgs)
    # ---- forfeit: C leaves for good ----
    Cp.evaluate("CR.net.conn.close();CR.net.peer.destroy();CR.net.conn=null;CR.net.started=false")  # no retry
    settle(pgs,3500)
    print('alive after C forfeits',A.evaluate("CR.S.alive"),Bp.evaluate("CR.S.alive"),'gone',A.evaluate("[...CR.net.gone]"))
    check('A vs B after forfeit',[A,Bp])
    # ---- restart from host => confirm, then lobby with only the 2 remaining humans ----
    A.click('#bRestart'); A.wait_for_timeout(200); print('confirm shown',A.locator('#ask').is_visible()); A.click('#bAskYes'); settle([A],900)
    print('lobby after restart',[p.locator('#lobby').is_visible() for p in (A,Bp)],'| ',A.inner_text('#lbSeats').replace('\n',' | '))
    Bp.click('#bReady'); A.wait_for_timeout(400)
    print('start button',A.locator('#bGo').is_visible(),A.inner_text('#bGo'),'enabled',not A.is_disabled('#bGo'))
    A.click('#bGo'); A.wait_for_function('CR.net.on',timeout=6000); Bp.wait_for_function('CR.net.on',timeout=6000); settle([A],500)
    print('2-player game n',A.evaluate("CR.S.n"),Bp.evaluate("CR.S.n"),'cur',A.evaluate("CR.S.cur"))
    check('after lobby restart',[A,Bp])
    print('errors',[p.errs for p in pgs])
    br.close()
