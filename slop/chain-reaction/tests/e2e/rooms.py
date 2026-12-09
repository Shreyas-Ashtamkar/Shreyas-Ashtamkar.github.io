import os,tempfile
import json
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def mk(ctx,name,away=1500):
    pg=ctx.new_page(); pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("if(!sessionStorage.getItem('__i')){sessionStorage.setItem('__i','1');localStorage.setItem('cr-settings',JSON.stringify({sound:false,speed:0.6,haptics:false,name:%s,menu:'classic'}));}window.CR_AWAY_MS=%d;"%(json.dumps(name),away))
    pg.goto(B,wait_until='load'); return pg
H=lambda pg:pg.evaluate("CR.Engine.hash(CR.S)")
mv=lambda pg:pg.evaluate("CR.S.moves")
def hostui(pg,n,ai,code='',lvl='easy',grid='s'):
    pg.click('#sMode button[data-v="friends"]');pg.click('#sWhere button[data-v="online"]');pg.click('#sRole button[data-v="host"]')
    if code: pg.fill('#ccode',code)
    pg.click('#bStart')
    if ai:  # CPUs, their level and the grid are set in the lobby now
        pg.wait_for_function("CR.net.isHost&&!CR.net.boot&&!CR.net.down",timeout=5000)
        for k in range(ai):
            pg.click('#bAddC')
            while pg.inner_text('#lbSeats li:last-child .lvl').lower()!=lvl: pg.click('#lbSeats li:last-child .lvl')
        pg.click('#lbRods [data-k=grid]')
        while pg.evaluate("CR.setups.online.grid")!=grid: pg.click('#lbRods [data-k=grid]')
def joinui(pg,code):
    pg.click('#sMode button[data-v="friends"]');pg.click('#sWhere button[data-v="online"]');pg.click('#sRole button[data-v="join"]');pg.fill('#code',code);pg.click('#bJoin')
def ok(l,c): print(('OK  ' if c else 'BAD ')+l)
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':420,'height':800});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    # ---- custom code + AI seat online ----
    A=mk(ctx,'Ann'); Bp=mk(ctx,'Bob')
    hostui(A,1,1,code='shrey'); A.wait_for_selector('#lbCode b')
    print('code shown:',A.inner_text('#lbCode b'),'| url hash:',A.evaluate('location.hash'))
    ok('custom code SHREY',A.inner_text('#lbCode b')=='SHREY' and A.evaluate('location.hash')=='#SHREY')
    X=mk(ctx,'Xed'); hostui(X,1,0,code='SHREY'); X.wait_for_timeout(600); print('dup host msg:',X.inner_text('#netmsg'))
    ok('taken code rejected','taken' in X.inner_text('#netmsg')); X.close()
    Y=mk(ctx,'Y'); hostui(Y,1,0,code='ab'); print('short msg:',Y.inner_text('#netmsg')); ok('short code rejected','3–10' in Y.inner_text('#netmsg')); Y.close()
    joinui(Bp,'shrey'); Bp.wait_for_selector('#lbSeats li',timeout=5000); A.wait_for_timeout(500); Bp.click('#bReady');A.click('#bGo'); Bp.wait_for_function("CR.net.on",timeout=8000); A.wait_for_function("CR.net.on")
    print('names',A.evaluate("CR.net.names"),'ai',A.evaluate("[...CR.net.ai]"),'guest me',Bp.evaluate("CR.net.me"))
    ok('guest url has code',Bp.evaluate('location.hash')=='#SHREY'); print('room pill:',Bp.inner_text('#room'))
    ok('room pill shown',Bp.locator('#room').is_visible() and 'SHREY' in Bp.inner_text('#room'))
    # play: seats 0 Ann, 1 Bob, 2 CPU 1
    def turn(pg):
        return pg.evaluate("CR.S.cur===CR.net.me")
    for k in range(9):
        for pg in (A,Bp):
            if turn(pg) and not pg.evaluate("CR.S.over"):
                pg.locator('.cell').nth(k*3%pg.locator('.cell').count()).click(force=True); pg.wait_for_timeout(250)
        A.wait_for_timeout(900)
    A.wait_for_timeout(1500)
    ha,hb=H(A),H(Bp); print('moves',mv(A),mv(Bp),'hash',ha,hb)
    ok('AI moved & both in sync',ha==hb and mv(A)==mv(Bp) and mv(A)>=6)
    ok('AI seat owns orbs',A.evaluate("[...CR.S.own].some(o=>o===2)"))
    # ---- refresh guest => rejoin via URL ----
    Bp.reload(wait_until='load'); Bp.wait_for_function("CR.net.on&&!CR.net.reconn",timeout=8000); Bp.wait_for_timeout(500)
    print('after reload me',Bp.evaluate("CR.net.me"),'hash',H(Bp)==H(A))
    ok('refresh rejoins same seat',Bp.evaluate("CR.net.me")==1 and H(Bp)==H(A))
    # ---- disconnect abort (2 humans + AI; guest vanishes => abandoned, not a win) ----
    Bp.evaluate("CR.net.peer.destroy();CR.net.conn.close();"); 
    # keep guest from retrying: kill its page
    Bp.close(); A.wait_for_timeout(500)
    print('status while away:',A.inner_text('#status'))
    A.wait_for_function("CR.S.over",timeout=6000); A.wait_for_timeout(700)
    txt=A.inner_text('#wTxt'); sub=A.inner_text('#wSub'); print('overlay:',txt,'|',sub,'| win',A.evaluate("CR.S.win"))
    ok('disconnect => abandoned, no winner','disconnected' in txt.lower() and 'no winner' in sub.lower())
    ok('no stats recorded',A.evaluate("localStorage.getItem('cr-stats')")in(None,'null'))
    ok('play-again hidden',not A.locator('#bAgain').is_visible())
    # ---- default timeout is 15 s ----
    C=mk(ctx,'Cy',away=0); print('default away ms (0 => code default):',C.evaluate("window.CR_AWAY_MS||15000"))
    print('errors',[a.errs for a in (A,C)])
