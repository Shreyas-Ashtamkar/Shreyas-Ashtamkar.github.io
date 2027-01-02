# Two and three phones through a stand-in for PeerJS: join by code, the host's options travel, moves stay identical, rejoin, leaving.
import os,sys,random
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def go(pg):  # the landing page is the main menu; most checks happen on the console
    if pg.is_visible('#play'): pg.click('#play')
def ok(c,label):
    print(('OK  ' if c else 'BAD ')+label); c or sys.exit(1)
errs=[]
def mk(ctx,name,extra=''):
    pg=ctx.new_page(); pg.on('pageerror',lambda e:errs.append(name+': '+str(e)))
    pg.add_init_script("window.CR_ZOOM=0;window.CR_PING_MS=700;window.CR_AWAY_MS=2500;if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('ad-console',JSON.stringify({tier:'expert',load:false,name:%r,sound:false,fast:true,seen:true}));localStorage.setItem('ad-tuning',%r)}"%(name,extra or '{}'))
    pg.goto(B); go(pg); return pg
def online(pg):
    pg.click('#netbox .cover'); pg.wait_for_timeout(500); pg.click('#net'); pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go'); pg.wait_for_timeout(1200)
def join(pg,code):
    online(pg); pg.click('#joinKey'); pg.fill('#jcode',code); pg.click('#jform button[type=submit]'); pg.wait_for_selector('#myname',timeout=8000)
state=lambda pg:pg.evaluate('JSON.stringify(AD.S)')
def settle(pgs,q):
    for pg in pgs: pg.wait_for_function('AD.net.q>=%d&&!AD.busy&&!AD.net.queue.length'%q,timeout=30000)
def play(pgs,turns):
    for t in range(turns):
        host=pgs[0]
        if host.evaluate('AD.net.L.win>=0'): return
        cur=host.evaluate('AD.net.L.cur'); pg=next(x for x in pgs if x.evaluate('AD.net.me')==cur); q=host.evaluate('AD.net.q')
        m=pg.evaluate("(()=>{const L=AD.S.c.map((c,i)=>({t:'place',i})).filter(m=>AD.G.legal(AD.S,m));return L[%d%%L.length]})()"%random.randrange(1000))
        n=pg.evaluate("(i=>{const r=document.getElementById('cv').getBoundingClientRect(),b=AD.B,k=r.width/(b.W+24);return[r.left+(b.pos[i].x+12)*k,r.top+(b.pos[i].y+12)*k]})(%d)"%m['i']); pg.mouse.click(*n)
        settle(pgs,q+1)
        ok(len({state(x) for x in pgs})==1,'turn %d identical'%t) if t%5==0 else (len({state(x) for x in pgs})==1 or ok(False,'differ at %d'%t))
def startGame(host,guests):
    for g in guests: g.click('#rme')
    guests[0].wait_for_selector('#setup.wait'); guests[0].wait_for_timeout(700); ok('Waiting for' in guests[0].text_content('#kp') and guests[0].is_hidden('#kmanual'),'a ready guest waits at the reactor: '+guests[0].text_content('#kp')); guests[0].screenshot(path='/tmp/ad-o-wait.png'); guests[0].click('#kback'); guests[0].wait_for_selector('#setup',state='hidden'); guests[0].click('#rme')
    host.click('#rme'); host.wait_for_function("!document.querySelector('#wellR .start').classList.contains('locked')",timeout=8000)
    host.click('#wellR .cover'); host.wait_for_timeout(450); host.click('#wellR .go')
    for pg in [host]+guests: pg.wait_for_function('AD.net.on&&!AD.net.holding',timeout=20000)
random.seed(4)
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':412,'height':775},service_workers='block') # one page is served an old copy
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    # separate storage per phone is not possible in one context, so each page seeds it before loading
    A=mk(ctx,'Ann','{"plasmaAbove":45,"laserWait":3}'); online(A); code=A.text_content('#code'); ok(len(code)==7,'host gets a room code')
    Bp=mk(ctx,'Bob'); join(Bp,code); A.wait_for_function('AD.net.seats.length===2&&AD.net.seats[1].sync',timeout=8000)
    ok(Bp.evaluate('[AD.RULES.plasmaAbove,AD.RULES.laserWait]')==[45,3],'guest holds the host\'s developer options')
    ok(A.evaluate("document.querySelector('#wellR .start').classList.contains('locked')"),'start locked until everyone is ready')
    ok(Bp.locator('#online .pick button:enabled').count()==0,'only the host can change the grid')
    A.screenshot(path='/tmp/ad-room1.png'); A.click('#online [data-sz][data-d="1"]'); A.click('#online [data-on=rod]'); Bp.wait_for_function('AD.net.size[0]===6&&AD.net.opt.rod===false',timeout=8000)
    # A board too big for one guest: they stay, can't be Ready, and the host is told who
    Bp.set_viewport_size({'width':320,'height':540})
    for k in range(60):
        if A.locator('#online [data-sz][data-d="1"]').is_enabled(): A.click('#online [data-sz][data-d="1"]')
    Bp.wait_for_function("document.querySelector('#rme')?.disabled",timeout=8000); ok('too big' in Bp.text_content('#lcdR'),'the guest is told: '+Bp.text_content('#lcdR'))
    A.wait_for_function("AD.net.seats[1].small",timeout=8000); ok('Bob' in A.text_content('#lcdR') and 'too small' in A.text_content('#seatsR').lower(),'the host sees who: '+A.text_content('#lcdR'))
    Bp.screenshot(path='/tmp/ad-toobig.png')
    for k in range(80):
        if A.evaluate("AD.net.size.join()!=='6,5'"): A.click('#online [data-sz][data-d="-1"]')
    Bp.wait_for_function("!document.querySelector('#rme').disabled",timeout=8000); ok(True,'Ready unlocks when the host picks a smaller board'); Bp.set_viewport_size({'width':412,'height':775}); Bp.wait_for_timeout(600)
    A.screenshot(path='/tmp/ad-room.png'); startGame(A,[Bp]); ok(Bp.is_hidden('#graph') and Bp.evaluate('AD.B.opt.rod')==False,'guest gets the host\'s switches'); play([A,Bp],16)
    ok(Bp.evaluate('[AD.B.size[0],AD.S.c.length]')==[6,30],'guest plays on the host\'s grid')
    Bp.set_viewport_size({'width':320,'height':540}); Bp.wait_for_timeout(600); ok(Bp.evaluate('AD.net.on&&!!AD.B'),'a guest who rotates or resizes mid-match stays in'); Bp.set_viewport_size({'width':412,'height':775})
    ok(Bp.locator('#again').is_hidden() and Bp.locator('#undo').is_hidden(),'no undo or rematch for a guest')
    q=A.evaluate('AD.net.q'); Bp.evaluate("AD.net.conn.send({t:'move',q:999,m:{t:'place',i:0}});AD.net.conn.send({t:'move',q:%d,m:{t:'quit',p:0}})"%q); A.wait_for_timeout(400); ok(A.evaluate('AD.net.q')==q,'stale and forged moves are ignored')
    Bp.evaluate('AD.net.conn.close()'); Bp.wait_for_function('AD.net.conn&&AD.net.conn.open',timeout=15000); Bp.wait_for_timeout(800); ok(state(A)==state(Bp) and not A.evaluate('AD.net.L.out[1]'),'a dropped guest reconnects into the same game')
    if A.evaluate('AD.net.L.win<0'): play([A,Bp],4)
    A.click('#exit'); go(A); Bp.wait_for_function('!AD.net.on',timeout=8000); ok(A.evaluate("document.getElementById('deck').dataset.at")=='mid','host exit goes to the console and closes the room')
    ok(Bp.locator('#left [data-sz][data-d="1"]:disabled, #left [data-on=laser]:disabled').count()==0,'a guest who has left can set up their own game again')
    for pg in ctx.pages: pg.close()
    A=mk(ctx,'Ann','{"laserWait":3}'); online(A); code=A.text_content('#code')
    Bp=mk(ctx,'Bob'); join(Bp,code); C=mk(ctx,'Cat'); join(C,code); A.wait_for_function('AD.net.seats.length===3&&AD.net.seats.every(s=>s.sync)',timeout=8000); A.wait_for_timeout(500)
    startGame(A,[Bp,C]); play([A,Bp,C],9)
    C.click('#exit'); go(C); A.wait_for_function('AD.net.L.out[2]',timeout=10000); Bp.wait_for_function('AD.S.out[2]&&!AD.busy',timeout=10000); A.wait_for_function('!AD.busy'); ok(state(A)==state(Bp),'a player who leaves is wiped out, the rest play on'); play([A,Bp],4)
    # endings: both phones see the card; only the host can start the next game
    def rig(pgs,kind):
        for pg in pgs: pg.evaluate("""k=>{const S=AD.G.fresh(2);S.moved=[3,3];const put=(i,o,n)=>Object.assign(S.c[i],{o,n});S.lw=[0,0];
          if(k==='chain'){put(0,0,1);put(1,1,1);}else{S.c.forEach((c,i)=>c.m=i===12?0:3);put(12,0,3);S.ch[0]=[1,0];}AD.S=S;AD.net.L=AD.S;}""",kind)
    def tapat(pg,i):
        pg.mouse.click(*pg.evaluate("i=>{const r=document.getElementById('cv').getBoundingClientRect(),b=AD.B,k=r.width/(b.W+24);return[r.left+(b.pos[i].x+12)*k,r.top+(b.pos[i].y+12)*k]}",i))
    def cards(): 
        for pg in (A,Bp): pg.wait_for_selector('#over',state='visible',timeout=10000)
        return A.text_content('#oh'),Bp.text_content('#oh')
    for pg in ctx.pages: pg.close()
    A=mk(ctx,'Ann','{"laserWait":3}'); online(A); code=A.text_content('#code')
    Bp=mk(ctx,'Bob'); join(Bp,code); A.wait_for_function('AD.net.seats.length===2&&AD.net.seats[1].sync',timeout=8000); A.wait_for_timeout(500); startGame(A,[Bp])
    rig([A,Bp],'chain'); tapat(A,0); t=cards(); ok(t[0]=='You win' and t[1]=='Ann wins','winner shown on both phones %s'%(t,))
    ok(Bp.locator('#oagain').is_hidden() and Bp.text_content('#oback')=='Console','a guest cannot start the next game')
    A.click('#oagain'); Bp.wait_for_selector('#over',state='hidden',timeout=8000); Bp.wait_for_function('AD.S.turn===0&&AD.S.win<0'); ok(A.is_hidden('#over'),'host play again restarts both')
    rig([A,Bp],'floor'); A.click('#lid'); A.wait_for_timeout(400); A.click('#beam'); tapat(A,12); t=cards(); ok(t==('Nobody wins','Nobody wins'),'all plasma: nobody wins on both')
    Bp.screenshot(path='/tmp/ad-over-guest.png'); A.click('#oback'); go(A); Bp.wait_for_selector('#pop:not([hidden])',timeout=8000); ok(Bp.is_hidden('#over') and not Bp.evaluate('AD.net.on') and not Bp.evaluate('AD.net.role'),'host console button closes the room and tells the guest')
    ok(A.evaluate("document.getElementById('deck').dataset.at")=='mid','host is on the console')
    for pg in ctx.pages: pg.close()
    # join, play, the guest reloads, the host asks for a rematch: the guest is still in the online room, and a second match starts
    A=mk(ctx,'Ann'); online(A); code=A.text_content('#code'); Bp=mk(ctx,'Bob'); join(Bp,code); A.wait_for_function('AD.net.seats.length===2&&AD.net.seats[1].sync',timeout=8000); startGame(A,[Bp]); play([A,Bp],4)
    r=A.evaluate('AD.net.rev'); Bp.reload(); Bp.wait_for_function('window.AD&&AD.net.on&&AD.S&&AD.S.turn>=4',timeout=20000); A.click('#again'); Bp.wait_for_function('!AD.net.on',timeout=8000); Bp.wait_for_selector('#myname',timeout=8000)
    ok(Bp.get_attribute('#net','aria-checked')=='true' and Bp.is_visible('#online') and Bp.is_hidden('#pass'),'a reloaded guest comes back to the online room'); startGame(A,[Bp]); play([A,Bp],4); ok(A.evaluate('AD.net.rev')>r,'the second match has its own number')
    for pg in ctx.pages: pg.close()
    # a phone on an old copy: told which versions clash
    A=mk(ctx,'Ann'); online(A); code=A.text_content('#code')
    old=ctx.new_page(); old.on('pageerror',lambda e:errs.append(str(e))); old.route(B,lambda r:r.fulfill(response=(x:=r.fetch()),body=__import__('re').sub(r'>v3\.0\.\d+<','>v1.0.0<',x.text())))
    old.add_init_script("window.CR_ZOOM=0;localStorage.setItem('ad-console',JSON.stringify({load:false,name:'Old',sound:false,seen:true}))"); old.goto(B); go(old); online(old); old.click('#joinKey'); old.fill('#jcode',code); old.click('#jform button[type=submit]'); old.wait_for_selector('#pop:not([hidden])',timeout=8000)
    ok('Both reload' in old.text_content('#pop') and A.evaluate('AD.net.seats.length')==1,'mixed versions are refused with a clear message')
    # an open tab behind the deployed build reloads before going online
    n=ctx.new_page(); n.on('pageerror',lambda e:errs.append(str(e))); n.add_init_script("const f=window.fetch;window.fetch=async(...a)=>a[1]&&a[1].cache==='no-store'?new Response('<a id=\"ver\" x>v9.9.9<'):f(...a)"); n.goto(B); n.wait_for_selector('#pop:not([hidden])',timeout=8000); ok('New version' in n.text_content('#pop'),'a stale copy is told to reload')
    # an alloy room: the mix and the size travel, and both phones build the same board
    for pg in ctx.pages: pg.close()
    A=mk(ctx,'Ann'); A.evaluate("localStorage.setItem('ad-console',JSON.stringify({...JSON.parse(localStorage.getItem('ad-console')),board:'mix'}))"); A.reload(); go(A); online(A); code=A.text_content('#code'); Bp=mk(ctx,'Bob'); join(Bp,code); A.wait_for_function('AD.net.seats.length===2&&AD.net.seats[1].sync',timeout=8000)
    A.click('#online [data-mix="3"]'); A.click('#online [data-sz][data-d="1"]'); Bp.wait_for_function('AD.net.board==="mix"&&AD.net.size[1]===345678&&AD.net.size.join()==="%s"'%A.evaluate('AD.net.size.join()'),timeout=8000); A.wait_for_timeout(500); A.screenshot(path='/tmp/ad-alloy-room.png')
    # a mix whose sizes here stop below the picked one still changes, for both (72 cells of triangles and squares, then octagons)
    for m in '5678': A.click('#online [data-mix="%s"]'%m)
    for _ in range(25):
        if A.locator('#online [data-sz][data-d="1"]').is_disabled(): break
        A.click('#online [data-sz][data-d="1"]')
    big=A.evaluate('AD.net.size.join()'); A.click('#online [data-mix="8"]'); Bp.wait_for_function('AD.net.size[1]===348&&AD.net.size.join()==="%s"'%A.evaluate('AD.net.size.join()'),timeout=8000); ok(big.endswith(',34'),'the mix changes from the biggest board too (%s to %s)'%(big,A.evaluate('AD.net.size.join()')))
    startGame(A,[Bp]); ok(A.evaluate('JSON.stringify(AD.B.poly)')==Bp.evaluate('JSON.stringify(AD.B.poly)'),'an alloy board is the same on both phones'); play([A,Bp],8); Bp.screenshot(path='/tmp/ad-alloy-game.png')
    ok(errs==[],'no page errors %s'%errs); br.close()
