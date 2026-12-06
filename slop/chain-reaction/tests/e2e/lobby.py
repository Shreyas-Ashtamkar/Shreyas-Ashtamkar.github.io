"""UI + lobby behaviour: menu button position, leave confirmation, custom-code placeholder, AI/friends independence,
ready toggles, no stray script text, clean lobby after a finished game."""
import os,json,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
bad=[]
def ok(l,c):
    print(('OK  ' if c else 'BAD ')+l)
    if not c: bad.append(l)
def mk(ctx,name):
    pg=ctx.new_page();pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,speed:0.6,haptics:false,name:%s,menu:'classic'}));window.CR_AWAY_MS=1500;"%json.dumps(name))
    pg.goto(B,wait_until='load');return pg
with sync_playwright() as p:
    br=p.chromium.launch();ctx=br.new_context(viewport={'width':420,'height':800})
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    A=mk(ctx,'Ann');Bp=mk(ctx,'Bob')
    # --- menu: friends/AI independent, humans >= 1, total <= 4, placeholder
    A.click('#sMode button[data-v="friends"]');A.click('#sWhere button[data-v="online"]');A.click('#sRole button[data-v="host"]')
    ok('custom-code placeholder',A.get_attribute('#ccode','placeholder')=='Custom code')
    ok('friends options 1..3 (no 0)',A.evaluate("[...document.querySelectorAll('#sF button')].map(b=>b.dataset.v).join()")=='1,2,3')
    ok('AI options start at 0',A.evaluate("[...document.querySelectorAll('#sA button')][0].dataset.v")=='0' and A.evaluate("CR.cfg.ai")==0)
    A.click('#sA button[data-v="2"]')
    ok('friends=1 + AI=2 -> total 4 allowed',A.evaluate("[CR.cfg.fr,CR.cfg.ai]")==[1,2])
    ok('friends 3 hidden-out when AI=2',A.evaluate("[...document.querySelectorAll('#sF button')].filter(b=>!b.hidden).map(b=>b.dataset.v).join()")=='1')
    A.click('#sA button[data-v="0"]');A.click('#sF button[data-v="3"]')
    ok('friends=3 -> AI capped to 0',A.evaluate("[CR.cfg.fr,CR.cfg.ai]")==[3,0])
    A.click('#sF button[data-v="1"]');A.click('#sA button[data-v="1"]');A.click('#sS button[data-v="s"]');A.click('#sL2 button[data-v="easy"]')
    A.click('#bStart');A.wait_for_selector('#lbCode b');code=A.inner_text('#lbCode b')
    ok('host sees lobby (menu hidden)',A.locator('#lobby').is_visible() and not A.locator('#menu').is_visible())
    ok('lobby lists 2 humans + 1 CPU',A.locator('#lbSeats li').count()==3)
    A.wait_for_timeout(200)
    ok('game behind lobby is inert',A.evaluate("document.getElementById('app').inert===true"))
    ok('focus moved into lobby',A.evaluate("!!document.activeElement.closest('#lobby')"))
    for _ in range(10): A.keyboard.press('Tab')
    ok('Tab never escapes the lobby',A.evaluate("!!document.activeElement.closest('#lobby')"))
    # a second guest cannot overfill (1 friend only)
    Bp.click('#sMode button[data-v="friends"]');Bp.click('#sWhere button[data-v="online"]');Bp.click('#sRole button[data-v="join"]');Bp.fill('#code',code);Bp.click('#bJoin')
    Bp.wait_for_selector('#lobby:not(.hide)',timeout=6000);A.wait_for_timeout(500)
    ok('guest sees lobby with names',('Ann' in Bp.inner_text('#lbSeats').title()) and 'Bob' in Bp.inner_text('#lbSeats').title())
    ok('not ready yet -> no game',not A.evaluate("CR.net.on"))
    A.click('#bReady');A.wait_for_timeout(400)
    ok('one ready only -> still waiting',not A.evaluate("CR.net.on") and not Bp.evaluate("CR.net.on"))
    ok('guest sees host ready',Bp.locator('#lbSeats li.rd').count()>=2)  # host + CPU
    Bp.click('#bReady');A.wait_for_timeout(300)
    Bp.click('#bReady');A.wait_for_timeout(300)   # toggle off
    ok('un-ready cancels start',not A.evaluate("CR.net.on"))
    Bp.click('#bReady');A.wait_for_function('CR.net.on',timeout=6000);Bp.wait_for_function('CR.net.on',timeout=6000)
    ok('all ready -> game starts for both',True)
    ok('3 players (2 humans + CPU)',A.evaluate("CR.S.n")==3 and Bp.evaluate("CR.S.n")==3)
    # --- no script text rendered, menu button below settings
    for nm,pg in (('host',A),('guest',Bp)):
        txt=pg.evaluate("document.body.innerText")
        ok(f'{nm}: no stray script text',"use strict" not in txt and "const $=" not in txt and len(txt)<400)
    ys=lambda pg,i:pg.evaluate("document.getElementById('%s').getBoundingClientRect().top"%i)
    ok('Menu sits below Settings',ys(A,'bMenu')>ys(A,'bSet'))
    # --- leave confirmation
    A.click('#bMenu');A.wait_for_timeout(200)
    ok('Menu asks before leaving a live game',A.locator('#ask').is_visible() and 'lose' in A.inner_text('#askB').lower())
    A.click('#bAskNo');ok('Keep playing dismisses',not A.locator('#ask').is_visible() and A.evaluate("CR.net.on"))
    A.close();Bp.close()
    # --- real finish: 2 humans, tiny board, play until someone wins
    A=mk(ctx,'Ann');Bp=mk(ctx,'Bob')
    A.click('#sMode button[data-v="friends"]');A.click('#sWhere button[data-v="online"]');A.click('#sRole button[data-v="host"]');A.click('#sS button[data-v="s"]');A.click('#bStart');A.wait_for_selector('#lbCode b');code=A.inner_text('#lbCode b')
    Bp.click('#sMode button[data-v="friends"]');Bp.click('#sWhere button[data-v="online"]');Bp.click('#sRole button[data-v="join"]');Bp.fill('#code',code);Bp.click('#bJoin');Bp.wait_for_selector('#lobby:not(.hide)',timeout=6000)
    A.click('#bReady');Bp.click('#bReady');A.wait_for_function('CR.net.on',timeout=6000);Bp.wait_for_function('CR.net.on',timeout=6000)
    pgs=[A,Bp];import random;random.seed(5)
    for step in range(300):
        if A.evaluate("CR.S.over"):break
        for pg in pgs:
            st=pg.evaluate("[CR.S.cur===CR.net.me&&!CR.S.over,[...Array(CR.S.R*CR.S.C).keys()].filter(i=>CR.Engine.legal(CR.S,i))]")
            if st[0] and st[1]:pg.locator('.cell').nth(random.choice(st[1])).click();A.wait_for_timeout(200)
        A.wait_for_timeout(120)
    A.wait_for_timeout(1500)
    ok('game finished, win overlay on both',A.locator('#win').is_visible() and Bp.locator('#win').is_visible())
    ok('overlay offers Back to lobby',Bp.inner_text('#bAgain').lower()=='back to lobby')
    Bp.click('#bAgain');A.wait_for_timeout(1000)
    ok('both in lobby',A.locator('#lobby').is_visible() and Bp.locator('#lobby').is_visible() and not A.locator('#win').is_visible())
    ok('board is clean (no leftover orbs)',all(pg.evaluate("[...CR.S.cnt].every(c=>c===0)&&CR.S.moves===0&&!CR.S.over") for pg in pgs) and all(pg.locator('#board .orbs').count()==0 for pg in pgs))
    ok('ready flags reset',all(pg.locator('#lbSeats li.rd').count()==0 for pg in pgs))
    ok('game does not auto-start',not A.evaluate("CR.net.on"))
    A.click('#bReady');Bp.click('#bReady');A.wait_for_function('CR.net.on',timeout=6000);Bp.wait_for_function('CR.net.on',timeout=6000)
    ok('second round starts, player order rotated',A.evaluate("CR.S.cur")==1 and Bp.evaluate("CR.S.cur")==1)
    ok('second round same state on both',A.evaluate("CR.Engine.hash(CR.S)")==Bp.evaluate("CR.Engine.hash(CR.S)"))
    print('errors',[pg.errs for pg in pgs]);ok('no page errors',not any(pg.errs for pg in pgs))
    br.close()
if bad:
    print('FAILED:',bad);sys.exit(1)
print('all lobby checks passed')
