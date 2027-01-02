# Every way a game can end, in each mode, brings up the win card; its buttons do what they say.
import os,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def go(pg):  # the landing page is the main menu; most checks happen on the console
    if pg.is_visible('#play'): pg.click('#play')
def ok(c,label):
    print(('OK  ' if c else 'BAD ')+label); c or sys.exit(1)
# Each position is one tap (or laser, or rod-free move) from the end. Cells are on the 5x6 square board.
SETUP="""kind=>{const S=AD.G.fresh(2);S.moved=[3,3];const put=(i,o,n)=>Object.assign(S.c[i],{o,n});
 if(kind==='chain'){put(0,0,1);put(1,1,1);}
 S.lw=[0,0];if(kind==='laser'){put(0,0,1);put(1,1,1);S.ch[0]=[1,0];}
 if(kind==='decay'){put(12,1,3);S.c[12].t=1;put(11,0,1);}
 if(kind==='melt'){put(0,0,1);put(1,1,1);S.heat=90;}
 if(kind==='floor'){S.c.forEach((c,i)=>c.m=i===12?0:3);put(12,0,3);S.ch[0]=[1,0];}
 return S;}"""
MOVE={'chain':0,'laser':0,'decay':11,'melt':0,'floor':12}
def tap(pg,i):
    x,y=pg.evaluate("i=>{const r=document.getElementById('cv').getBoundingClientRect(),s=r.width/(AD.B.W+2*AD.M),p=AD.B.pos[i];return[r.x+(p.x+AD.M)*s,r.y+(p.y+AD.M)*s]}",i); pg.mouse.click(x,y)
def act(pg,kind):
    if kind in('laser','floor'): pg.click('#lid'); pg.wait_for_timeout(400); pg.click('#beam')
    tap(pg,MOVE[kind])
def over(pg): pg.wait_for_selector('#over',state='visible',timeout=9000); return pg.text_content('#oh')
with sync_playwright() as p:
    br=p.chromium.launch(); errs=[]
    def page(ctx,name,extra):
        pg=ctx.new_page(); pg.on('pageerror',lambda e:errs.append(name+': '+str(e)))
        pg.add_init_script("window.CR_ZOOM=0;window.CR_BOT_MS=50;window.CR_PING_MS=700;localStorage.setItem('ad-console',JSON.stringify(Object.assign({tier:'expert',load:false,name:'%s',sound:false,fast:true,seen:true},%s)));"%(name,extra)); pg.goto(B); go(pg); return pg
    for mode in('bot','human'):
        ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'%s'}"%mode); pg.route('**/peerjs*',lambda r:r.abort())
        pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
        for kind in MOVE:
            pg.evaluate("k=>{AD.S=(%s)(k)}"%SETUP,kind); act(pg,kind); title=over(pg)
            ok(pg.evaluate('AD.S.win')>=0 and ('Nobody' in title)==(kind=='floor'),mode+': '+kind+' ends with "'+title+'"')
            if kind=='chain': pg.screenshot(path='/tmp/ad-over-%s.png'%mode)
            pg.click('#oagain'); ok(pg.is_hidden('#over') and pg.evaluate('AD.S.turn===0&&AD.S.win<0'),mode+': play again restarts')
        pg.evaluate("k=>{AD.S=(%s)(k)}"%SETUP,'chain'); act(pg,'chain'); over(pg); pg.click('#oback'); go(pg)
        ok(pg.is_hidden('#game') and pg.get_attribute('#deck','data-at')=='mid',mode+': win card goes to the console')
        pg.screenshot(path='/tmp/ad-back-%s.png'%mode); ctx.close()
    # the pulse goes from 1 s to 0.4 s and never stops; a rod holds it steady
    ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'human'}"); pg.route('**/peerjs*',lambda r:r.abort())
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    got=pg.evaluate("[5,4,3,2,1].map(t=>Math.round(AD.pulseOf({t},false,1).period))"); ok(got[0]==1000 and got[1]==1000 and got[-1]==400 and got==sorted(got,reverse=True),'pulse speeds up: %s'%got)
    ok(pg.evaluate("AD.pulseOf({t:1},true,1).period")==0,'held by a rod: steady'); ctx.close()
    # glow and numbers are two separate switches
    ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'human'}"); pg.route('**/peerjs*',lambda r:r.abort())
    pg.click('[id^=gear]:visible'); pg.click('[data-t=num]'); ok(pg.evaluate("(o=>o.num&&o.glow)(JSON.parse(localStorage.getItem('ad-console')))"),'numbers on, glow still on'); pg.click('#sok')
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    pg.evaluate("(()=>{const S=AD.G.fresh(2),C=5;S.moved=[3,3];S.turn=9;const put=(i,o,n,t)=>Object.assign(S.c[i],{o,n,t});put(0,0,1,4);put(12,0,3,1);put(14,1,3,3);S.w[AD.B.eid['12_13']]=1;put(27,1,2,2);AD.S=S})()"); pg.wait_for_timeout(500)
    pg.screenshot(path='/tmp/ad-number.png'); ctx.close()
    ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'human',glow:false}"); pg.route('**/peerjs*',lambda r:r.abort())
    pg.click('[id^=gear]:visible'); on=lambda k:pg.get_attribute('[data-t=%s]'%k,'aria-checked')=='true'; ok(on('num') and not on('glow'),'old settings with the glow off keep their numbers'); pg.click('[data-t=glow]'); ok(on('num') and on('glow'),'turning one on leaves the other'); pg.click('[data-t=num]'); ok(on('glow') and not on('num'),'and off too'); ctx.close()
    # the count on the Energizer goes down, and Undo gives it back
    ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'human'}"); pg.route('**/peerjs*',lambda r:r.abort())
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    pg.evaluate("(()=>{const S=AD.G.fresh(2);S.lw=[0,0];S.moved=[3,3];[[0,0,1],[20,0,1],[29,1,1]].forEach(([i,o,n])=>Object.assign(S.c[i],{o,n}));S.ch[0]=[1,0,0,0];AD.S=S})()")
    pg.click('#lid'); pg.wait_for_timeout(400); pg.click('#beam'); tap(pg,0); pg.wait_for_function('!AD.busy&&AD.S.ch[0][0]===0')
    ok(pg.evaluate('AD.S.cur')==1,'firing is the whole turn'); tap(pg,29); pg.wait_for_function('!AD.busy&&AD.S.cur===0')
    ok(pg.text_content('#beam .badge')=='0' and pg.locator('#lid').is_disabled(),'no shots left: cover locked')
    pg.screenshot(path='/tmp/ad-wait.png'); pg.click('#undo'); pg.click('#undo'); ok(pg.evaluate('AD.S.ch[0][0]===1') and pg.text_content('#lid')=='Lift','undo gives the shot back'); ctx.close()
    # the special boards picker is a dialog: the crowd warning waits for it, and focus goes back to the button
    ctx=br.new_context(viewport={'width':360,'height':740},has_touch=True,is_mobile=True); pg=page(ctx,'ann',"{mode:'human',people:8,board:'mix',boards:{mix:[21,45678]}}"); pg.route('**/peerjs*',lambda r:r.abort())
    pg.click('button:has-text("Configure"), [aria-label*=Configur]'); pg.wait_for_timeout(1500); pg.click('#pass [data-kind=special]'); pg.wait_for_timeout(2500)
    ok(pg.is_visible('#spsheet') and pg.is_hidden('#advise') and pg.evaluate("document.getElementById('spsheet').contains(document.activeElement)"),'no warning over the picker')
    ok(pg.is_visible('#spsheet [data-sp="900005"] small'),'board names show on touch screens'); pg.click('#spclose'); pg.wait_for_selector('#advise',state='visible',timeout=5000); ok(True,'the warning comes after it closes'); ctx.close()
    # three players: a knock-out gets a notice and play goes on (online endings are in online.py)
    ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'human',people:3}"); pg.route('**/peerjs*',lambda r:r.abort())
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    pg.evaluate("(()=>{const S=AD.G.fresh(3);S.moved=[3,3,3];[[0,0,1],[1,1,1],[29,2,1]].forEach(([i,o,n])=>Object.assign(S.c[i],{o,n}));AD.S=S})()"); tap(pg,0)
    pg.wait_for_selector('#toast',state='visible'); ok('out' in pg.text_content('#toast'),'knock-out notice: '+pg.text_content('#toast'))
    pg.screenshot(path='/tmp/ad-out.png'); ok(pg.is_hidden('#over') and pg.evaluate('AD.S.win<0'),'play goes on'); br.close()
    ok(not errs,'no page errors '+str(errs[:3]))
