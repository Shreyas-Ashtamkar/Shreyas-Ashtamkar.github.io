import os,tempfile
import json,random
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def mk(ctx,name):
    pg=ctx.new_page(); pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,speed:0.6,haptics:false,name:%s,menu:'classic'}));window.CR_AWAY_MS=1500;"%json.dumps(name))
    pg.goto(B,wait_until='load'); return pg
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':420,'height':800})
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    A=mk(ctx,'Ann'); Bp=mk(ctx,'Bob')
    A.click('#sMode button[data-v="friends"]'); A.click('#sWhere button[data-v="online"]'); A.click('#sRole button[data-v="host"]'); A.click('#sS button[data-v="s"]'); A.click('#bStart'); A.wait_for_selector('#lbCode b')
    code=A.inner_text('#lbCode b'); Bp.click('#sMode button[data-v="friends"]'); Bp.click('#sWhere button[data-v="online"]'); Bp.click('#sRole button[data-v="join"]'); Bp.fill('#code',code); Bp.click('#bJoin'); A.wait_for_timeout(900)
    A.click('#bReady'); Bp.click('#bReady'); A.wait_for_function('CR.net.on',timeout=6000); Bp.wait_for_function('CR.net.on',timeout=6000); A.wait_for_timeout(500)
    print('names',A.evaluate("CR.net.names"),Bp.evaluate("CR.net.names"),'grid',A.evaluate("[CR.S.R,CR.S.C]"),Bp.evaluate("[CR.S.R,CR.S.C]"))
    pgs=[A,Bp]; random.seed(3)
    for step in range(400):
        if A.evaluate("CR.S.over"): break
        for pg in pgs:
            me=pg.evaluate("CR.net.me"); 
            if pg.evaluate("CR.S.cur")==me and not pg.evaluate("CR.S.over"):
                legal=pg.evaluate("[...Array(CR.S.R*CR.S.C).keys()].filter(i=>CR.Engine.legal(CR.S,i))")
                pg.locator('.cell').nth(random.choice(legal)).click(); A.wait_for_timeout(350)
        A.wait_for_timeout(150)
    A.wait_for_timeout(1500)
    hs=[pg.evaluate("CR.Engine.hash(CR.S)") for pg in pgs]; H=lambda pg:pg.evaluate('CR.Engine.hash(CR.S)')
    print('game over',[pg.evaluate("CR.S.over") for pg in pgs],'win',[pg.evaluate("CR.S.win") for pg in pgs],'hash same',len(set(hs))==1,'moves',A.evaluate("CR.S.moves"))
    print('overlay',[pg.inner_text('#wTxt') for pg in pgs],[pg.locator('#win').is_visible() for pg in pgs])
    print('record',A.inner_text('#wSub'),'|',Bp.inner_text('#wSub'))
    A.screenshot(path=os.path.join(tempfile.gettempdir(),'v2-win.png'))
    # guest asks for a rematch from the win overlay => everybody lands in a CLEAN lobby
    print('button label',Bp.inner_text('#bAgain'))
    Bp.click('#bAgain'); A.wait_for_timeout(900)
    clean=[pg.evaluate("[...CR.S.cnt].every(c=>c===0)&&CR.S.moves===0") for pg in pgs]
    print('after rematch: lobby visible',[pg.locator('#lobby').is_visible() for pg in pgs],'win hidden',[not pg.locator('#win').is_visible() for pg in pgs],'board clean',clean,'on',[pg.evaluate('CR.net.on') for pg in pgs])
    print('seats',A.inner_text('#lbSeats').replace('\n',' | '))
    A.click('#bReady'); A.wait_for_timeout(400); print('after host ready:',A.inner_text('#lbMsg'),'| guest sees:',Bp.inner_text('#lbSeats').replace('\n',' | '))
    Bp.click('#bReady'); A.wait_for_function('CR.net.on',timeout=6000); Bp.wait_for_function('CR.net.on',timeout=6000); A.wait_for_timeout(500)
    print('round 2 started: first to move',[pg.evaluate("CR.S.cur") for pg in pgs],'hash same',H(A)==H(Bp))
    # host leaves -> guest sees overlay
    A.click('#bMenu'); A.wait_for_timeout(200); print('host confirm shown',A.locator('#ask').is_visible()); A.click('#bAskYes'); Bp.wait_for_timeout(500)
    print('host left overlay:',Bp.inner_text('#wTxt'),Bp.locator('#bAgain').is_visible())
    # join bad code
    Bp.click('#bMenu2'); Bp.click('#sMode button[data-v="friends"]'); Bp.click('#sWhere button[data-v="online"]'); Bp.click('#sRole button[data-v="join"]'); Bp.fill('#code','ZZZZZ'); Bp.click('#bJoin'); Bp.wait_for_timeout(1500)
    print('bad code msg:',Bp.inner_text('#netmsg'))
    print('errors',[p.errs for p in pgs])
    br.close()
