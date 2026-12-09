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
    br=p.chromium.launch();ctx=br.new_context(viewport={'width':420,'height':800});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    A=mk(ctx,'Ann');Bp=mk(ctx,'Bob')
    # --- hosting: the menu only asks for an optional code; CPUs, grid and colours live in the lobby
    A.click('#sMode button[data-v="friends"]');A.click('#sWhere button[data-v="online"]');A.click('#sRole button[data-v="host"]')
    ok('custom-code placeholder',A.get_attribute('#ccode','placeholder')=='Custom code')
    ok('no friends/AI/grid rows in the menu',not any(A.locator(i).is_visible() for i in ['#rowFr','#rowAi','#rowLvl2','#rowGrid']))
    A.click('#bStart');A.wait_for_selector('#lbCode b');code=A.inner_text('#lbCode b')
    A.wait_for_function("!CR.net.boot",timeout=5000)
    ok('host sees lobby (menu hidden)',A.locator('#lobby').is_visible() and not A.locator('#menu').is_visible())
    ok('host alone: Start disabled, no Ready button',A.is_disabled('#bGo') and not A.locator('#bReady').is_visible())
    A.click('#bAddC');A.click('#lbSeats li:last-child .lvl');A.click('#lbSeats li:last-child .lvl')
    ok('host added a CPU at easy',A.locator('#lbSeats li').count()==2 and A.inner_text('#lbSeats li:last-child .lvl').lower()=='easy')
    for _ in range(3): A.click('#bAddC') if not A.is_disabled('#bAddC') else None
    ok('at most 3 CPUs',A.locator('#lbSeats li.cpu').count()==3 and A.is_disabled('#bAddC'))
    A.click('#lbSeats li:last-child [data-a=rm]');A.click('#lbSeats li:last-child [data-a=rm]')
    A.wait_for_timeout(200)
    ok('game behind lobby is inert',A.evaluate("document.getElementById('app').inert===true"))
    ok('focus moved into lobby',A.evaluate("!!document.activeElement.closest('#lobby')"))
    for _ in range(10): A.keyboard.press('Tab')
    ok('Tab never escapes the lobby',A.evaluate("!!document.activeElement.closest('#lobby')"))
    Bp.click('#sMode button[data-v="friends"]');Bp.click('#sWhere button[data-v="online"]');Bp.click('#sRole button[data-v="join"]');Bp.fill('#code',code);Bp.click('#bJoin')
    Bp.wait_for_selector('#lobby:not(.hide)',timeout=6000);A.wait_for_timeout(500)
    ok('guest sees lobby with names',('Ann' in Bp.inner_text('#lbSeats').title()) and 'Bob' in Bp.inner_text('#lbSeats').title())
    ok('guest: Ready button, never Start',Bp.locator('#bReady').is_visible() and not Bp.locator('#bGo').is_visible())
    ok('guest not ready -> host Start disabled',A.is_disabled('#bGo') and 'ready' in A.inner_text('#lbMsg').lower())
    Bp.click('#bReady');A.wait_for_timeout(300)
    ok('guest ready -> host Start enabled, nothing auto-starts',not A.is_disabled('#bGo') and not A.evaluate("CR.net.on"))
    Bp.click('#bReady');A.wait_for_timeout(300)   # toggle off
    ok('un-ready disables Start again',A.is_disabled('#bGo'))
    Bp.click('#bReady');A.wait_for_timeout(300)
    A.click('#lbRods [data-k=grid]');A.wait_for_timeout(300)
    ok('host changes the grid -> guest must confirm again',A.is_disabled('#bGo') and Bp.inner_text('#bReady').lower().startswith('i'))
    gc=Bp.evaluate("CR.net.lob.seats[CR.net.me].c");Bp.click('#lbSeats li.me [data-a=col]');A.wait_for_timeout(300)
    nc=Bp.evaluate("CR.net.lob.seats[CR.net.me].c");cs=A.evaluate("CR.net.lob.seats.map(s=>s.c)")
    ok('guest picks a new colour, still unique',nc!=gc and len(set(cs))==len(cs))
    Bp.click('#bReady');A.wait_for_timeout(300);A.click('#bGo');A.wait_for_function('CR.net.on',timeout=6000);Bp.wait_for_function('CR.net.on',timeout=6000)
    ok('host Start -> game starts for both',True)
    ok('everyone shares the seat colours',A.evaluate("CR.net.cols")==Bp.evaluate("CR.net.cols") and Bp.evaluate("CR.net.cols")[1]==nc)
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
    A.click('#sMode button[data-v="friends"]');A.click('#sWhere button[data-v="online"]');A.click('#sRole button[data-v="host"]');A.click('#bStart');A.wait_for_selector('#lbCode b');code=A.inner_text('#lbCode b')
    Bp.click('#sMode button[data-v="friends"]');Bp.click('#sWhere button[data-v="online"]');Bp.click('#sRole button[data-v="join"]');Bp.fill('#code',code);Bp.click('#bJoin');Bp.wait_for_selector('#lobby:not(.hide)',timeout=6000)
    Bp.click('#bReady');A.click('#bGo');A.wait_for_function('CR.net.on',timeout=6000);Bp.wait_for_function('CR.net.on',timeout=6000)
    pgs=[A,Bp];import random;random.seed(5)
    for step in range(900):  # a 3-player game on the medium grid can need ~300 rounds of this loop; it exits as soon as the game ends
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
    Bp.click('#bReady');A.click('#bGo');A.wait_for_function('CR.net.on',timeout=6000);Bp.wait_for_function('CR.net.on',timeout=6000)
    ok('second round starts, player order rotated',A.evaluate("CR.S.cur")==1 and Bp.evaluate("CR.S.cur")==1)
    ok('second round same state on both',A.evaluate("CR.Engine.hash(CR.S)")==Bp.evaluate("CR.Engine.hash(CR.S)"))
    print('errors',[pg.errs for pg in pgs]);ok('no page errors',not any(pg.errs for pg in pgs))
    # a saved online setup where the host and a bot share a colour is corrected, and the fix is saved
    Cx=ctx.new_page();Cx.add_init_script("localStorage.setItem('cr-setup',JSON.stringify({online:{col:2,cpus:[{k:'c',col:2,lvl:'easy'}]}}));localStorage.setItem('cr-settings',JSON.stringify({sound:false,menu:'classic',name:'Cy'}))")
    Cx.goto(B,wait_until='load');Cx.wait_for_timeout(300)
    cs=Cx.evaluate("[CR.setups.online.col,CR.setups.online.cpus[0].col]")
    ok('host/bot colour clash fixed on load',cs[0]!=cs[1])
    Cx.click('#sMode button[data-v="friends"]');Cx.click('#sWhere button[data-v="online"]');Cx.click('#sRole button[data-v="host"]');Cx.click('#bStart')
    Cx.wait_for_function("CR.net.isHost&&!CR.net.boot",timeout=5000)
    seat=Cx.evaluate("CR.net.lob.seats.map(s=>s.c)");saved=Cx.evaluate("(o=>[o.col,o.cpus[0].col])(JSON.parse(localStorage.getItem('cr-setup')).online)")
    ok('lobby shows the corrected colours and they are saved',len(set(seat))==2 and saved==seat)
    Cx.close()
    A.close();Bp.close()
    # --- caps: 4 people + 3 CPUs = 7; a 5th person is turned away; each CPU keeps its own level
    ps=[mk(ctx,n) for n in ['Hal','Ida','Jo','Kai','Lu']];A=ps[0]
    A.click('#sMode button[data-v="friends"]');A.click('#sWhere button[data-v="online"]');A.click('#sRole button[data-v="host"]');A.click('#bStart')
    A.wait_for_function("CR.net.isHost&&!CR.net.boot",timeout=5000);code=A.inner_text('#lbCodeV')
    while A.locator('#lbSeats li.cpu').count(): A.click('#lbSeats li.cpu [data-a=rm]')   # the room remembers CPUs from last time
    for lv in ['medium','hard','easy']:
        A.click('#bAddC')
        while A.inner_text('#lbSeats li:last-child .lvl').lower()!=lv: A.click('#lbSeats li:last-child .lvl')
    for g in ps[1:]:
        g.click('#sMode button[data-v="friends"]');g.click('#sWhere button[data-v="online"]');g.click('#sRole button[data-v="join"]');g.fill('#code',code);g.click('#bJoin');g.wait_for_timeout(700)
    A.wait_for_timeout(500)
    ok('room holds 4 people + 3 CPUs',A.locator('#lbSeats li').count()==7 and A.locator('#lbSeats li.cpu').count()==3)
    ok('5th person is turned away',ps[4].locator('#win').is_visible() and 'full' in ps[4].inner_text('#wTxt').lower())
    ok('7 seats, 7 different colours',len(set(A.evaluate("CR.net.lob.seats.map(s=>s.c)")))==7)
    ok('5+ players -> large grid by default',A.evaluate("CR.setups.online.grid")=='l')
    for g in ps[1:4]: g.click('#bReady')
    A.click('#bGo')
    for g in ps[:4]: g.wait_for_function('CR.net.on',timeout=8000)
    ok('7-player game everywhere',all(g.evaluate("CR.S.n")==7 for g in ps[:4]))
    ok('each CPU plays at its own level',A.evaluate("[4,5,6].map(p=>CR.net.lvls[p])")==['medium','hard','easy'])
    ok('everyone sees the same colours',len({str(g.evaluate("CR.net.cols")) for g in ps[:4]})==1)
    ok('no page errors (big room)',not any(g.errs for g in ps))
    br.close()
if bad:
    print('FAILED:',bad);sys.exit(1)
print('all lobby checks passed')
