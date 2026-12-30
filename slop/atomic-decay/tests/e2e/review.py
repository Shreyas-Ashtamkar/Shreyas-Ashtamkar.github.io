# The PR 29 review findings, driven through the screen. Every case runs; the last line says how many failed.
import os,sys,json,traceback
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
bad=[]
def go(pg):  # the landing page is the main menu; most checks happen on the console
    if pg.is_visible('#play'): pg.click('#play')
def ok(c,label):
    print(('OK  ' if c else 'BAD ')+label); c or bad.append(label)
def page(br,cfg=None,init='',w=360,h=740,online=False,**kw):
    ctx=br.new_context(viewport={'width':w,'height':h},**kw); ctx.route('**/peerjs*',lambda r:r.abort())
    if online: ctx.add_init_script(MOCK)
    pg=ctx.new_page(); pg.errs=[]; pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.set_default_timeout(6000)
    base="window.CR_ZOOM=0;window.CR_BOT_MS=50;"+init+";"
    if cfg is not None: base+="if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('ad-console',JSON.stringify(%s));}"%json.dumps(dict({'seen':True,'sound':False,'load':False},**cfg))
    pg.add_init_script(base); pg.goto(B); go(pg); return pg
def start(pg):
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go'); pg.wait_for_timeout(300)
def at(pg,what,i):
    q=pg.evaluate("([w,i])=>{const r=document.getElementById('cv').getBoundingClientRect(),b=AD.B,p=w==='e'?b.edges[i]:b.pos[i],k=r.width/(b.W+24);return[r.left+(p.x+12)*k,r.top+(p.y+12)*k]}",[what,i]); pg.mouse.click(*q)
def idle(pg): pg.wait_for_function('!AD.busy'); pg.wait_for_timeout(40)
def brief(pg):
    while pg.is_visible('#brief'): pg.click('#bok')
def solve(pg):
    for m in pg.evaluate('AD.drill.T.L.sol.map(m=>AD.drill.T.real(m))'):
        t=m['t']
        if t=='place': at(pg,'c',m['i'])
        elif t=='laser': pg.click('#lid'); pg.wait_for_timeout(420); pg.click('#beam'); m['d']<0 and pg.click('#beam'); at(pg,'c',m['i'])
        elif t=='ext': pg.click('#ext'); at(pg,'c',m['i'])
        else:
            rod=pg.evaluate('AD.S.w[%d]>0'%m['e']); [pg.click('#graph') for _ in range(3) if pg.get_attribute('#graph','data-mode')!=('plus' if m['d']>0 else 'minus')]; at(pg,'e',m['e'])
            if rod:
                pg.click('#rodplus' if m['d']>0 else '#rodminus')
            elif pg.get_attribute('#graph','aria-pressed')=='true': pg.click('#graph')
        idle(pg)
    pg.wait_for_selector('#over',state='visible')
learned=lambda pg:(pg.click('#menu') if pg.is_visible('#menu') else None, pg.click('#learn'), pg.locator('#llist .key.done').count(), pg.click('#lclose'))[2]
walls=lambda pg:pg.evaluate('JSON.stringify([AD.S.w,AD.S.ch,AD.S.turn,AD.S.used])')

def G1(br):
    deny="{const w=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==='ad-lessons')throw new DOMException('quota','QuotaExceededError');return w.call(this,k,v)}}"
    pg=page(br,{},deny); pg.click('#menu'); pg.click('#learn'); pg.click('#llist .key >> nth=0'); said=[]
    for k in range(4):
        brief(pg); solve(pg); said.append(pg.text_content('#op'))
        if k<3: pg.click('#oagain')
    pg.click('#oback'); go(pg); ok(learned(pg)==4,'G1 four solved lessons count although saving fails')
    ok(sum('can’t save' in s for s in said)==1,'G1 says once that progress is for this session')
    pg=page(br,{},"localStorage.setItem('ad-lessons','{not json')"); ok(learned(pg)==0 and not pg.errs,'G1 a broken store reads as no progress')
    pg=page(br,{},"localStorage.setItem('ad-lessons',JSON.stringify(['Count the sides']))"); pg.click('#menu'); pg.click('#learn'); ok(pg.locator('#llist .key:disabled').count()==10,'G1 progress saved under lesson titles still counts')
def A1(br):
    for board,first,edge in[('hex',0,4),('pent',1,7)]:
        pg=page(br,{'tier':'expert','load':False,'board':board,'mode':'human'}); start(pg); at(pg,'c',first); idle(pg)
        pg.click('#graph'); was=walls(pg); at(pg,'e',edge); pg.wait_for_timeout(800)
        ok(pg.evaluate('!AD.G.legal(AD.S,{t:"wall",e:%d,d:1})'%edge) and walls(pg)==was,'A1 %s: a tap on a wall that can’t take a rod spends nothing'%board)
        good=pg.evaluate('AD.B.edges.findIndex((q,e)=>AD.G.legal(AD.S,{t:"wall",e,d:1}))'); at(pg,'e',good); idle(pg)
        ok(pg.evaluate('[AD.S.w.filter(Boolean).length,AD.S.w[%d]]'%good)==[1,1],'A1 %s: a tap on a good wall places exactly there'%board)
def A2(br):
    pg=page(br,{'tier':'expert','load':False,'board':'hex','mode':'human'}); start(pg); at(pg,'c',5); idle(pg); pg.click('#graph'); pg.focus('#cv')
    n=pg.evaluate('AD.B.edges.length'); seen=set(); found=False
    for k in range(n+1):
        pg.keyboard.press('PageDown'); t=pg.evaluate("(document.getElementById('sr')||{}).textContent||''"); seen.add(t)
        if 'cell 6 of' in t and 'cell 7 of' in t: found=True; break
    seen=set()
    for k in range(n): pg.keyboard.press('PageDown'); seen.add(pg.evaluate("(document.getElementById('sr')||{}).textContent||''").split(',')[0])
    ok(len(seen)==n,'A2 stepping reaches every wall (%d of %d)'%(len(seen),n))
    pg.keyboard.press('Home'); found=False
    for k in range(n+1):
        pg.keyboard.press('PageDown'); t=pg.evaluate("(document.getElementById('sr')||{}).textContent||''")
        if 'cell 6 of' in t and 'cell 7 of' in t: found=True; break
    if found: pg.keyboard.press('Enter'); idle(pg)
    ok(found and pg.evaluate('AD.S.w[AD.B.eid["5_6"]]')==1,'A2 the wall the arrows never reached is picked by keyboard')
def A3(br):
    pg=page(br,{'tier':'expert','load':False,'mode':'human'}); start(pg); at(pg,'c',0); idle(pg); pg.focus('#cv'); sr=lambda:pg.evaluate("(document.getElementById('sr')||{}).textContent||''")
    pg.keyboard.press('Home'); a=sr(); pg.keyboard.press('ArrowRight'); b=sr()
    ok('Row 1, column 1' in a and '1 of 2' in a and 'column 2' in b and 'empty' in b,'A3 the focused cell is described: '+a)
def A4(br):
    pg=page(br,{}); pg.click('#menu'); pg.click('#learn'); pg.click('#llist .key >> nth=0'); was=pg.evaluate('[AD.drill.T.left,JSON.stringify(AD.S.c)]')
    for k in['Tab','Tab','Tab','Tab','ArrowRight','Enter']: pg.keyboard.press(k)
    pg.wait_for_timeout(200); ok(pg.evaluate('[AD.drill.T.left,JSON.stringify(AD.S.c)]')==was,'A4 no move can be made behind the briefing')
    brief(pg)
    at(pg,'c',0); idle(pg); ok(pg.evaluate('AD.drill.T.left')==was[0]-1,'A4 and one tap is one move once it is closed')
def A5(br):
    pg=page(br,{'tier':'expert','load':False,'mode':'human'}); start(pg)
    pg.evaluate("AD.RULES.plasmaAbove=50") # a line of 50 on this board
    pg.evaluate("(()=>{const S=AD.G.fresh(2);for(let i=0;i<16;i++)Object.assign(S.c[i],{o:i&1,n:AD.G.need(S,i)-1});AD.G.press(S);AD.S=S;})()"); pg.wait_for_timeout(2000); hi=pg.evaluate("[AD.S.heat,document.getElementById('gauge').classList.contains('hot')]")
    pg.evaluate("(()=>{const S=AD.S;Object.assign(S.c[15],{o:-1,n:0});AD.G.press(S);AD.S=S;})()"); pg.wait_for_timeout(2000); lo=pg.evaluate("[AD.S.heat,AD.G.above(),document.getElementById('gauge').classList.contains('hot')]")
    ok(hi[1] and lo[0]<=lo[1] and not lo[2],'A5 falling to the line (%.1f then %.1f) stops reading hot'%(hi[0],lo[0]))
def R3(br):
    pg=page(br,{'mode':'human'},w=320,h=568,reduced_motion='reduce'); start(pg); at(pg,'c',0); idle(pg); shot=lambda:pg.locator('#cv').screenshot()
    set_=lambda t:pg.evaluate('(()=>{const S=AD.S;S.c[0].t=%d;AD.S=S;})()'%t)
    set_(1); pg.wait_for_timeout(200); a=shot(); set_(5); pg.wait_for_timeout(200); ok(a!=shot(),'R3 reduced motion still shows the countdown')
def R4(br):
    pg=page(br,{'tier':'expert','load':False,'mode':'human'}); start(pg); at(pg,'c',0); idle(pg); pg.click('#graph'); pg.wait_for_timeout(200)
    pg.evaluate("(()=>{window.__n=0;const f=AD.G.legal;AD.G.legal=(...a)=>{window.__n++;return f(...a)}})()"); pg.wait_for_timeout(600); ok(pg.evaluate('__n')==0,'R4 an idle pulse asks the engine nothing')
def R6(br):
    pg=page(br,{'tier':'expert','load':False,'mode':'human'}); start(pg); at(pg,'c',0); idle(pg); pg.click('#graph'); at(pg,'e',0); idle(pg); at(pg,'c',29); idle(pg)
    pg.click('#graph'); at(pg,'e',0); pg.click('#rodplus'); idle(pg); ok('make your move' not in pg.text_content('#msg'),'R6 a whole-turn rod action does not ask the last player to move')
def R8(br):
    pg=page(br,{},w=320,h=568); pg.evaluate("document.getElementById('console').scrollTop=1e4"); b=pg.locator('#well').bounding_box(); ok(b['y']+b['height']<=568,'R8 the last row is reachable at 320x568')

def room(br,host_name,guest_name,extra=''):
    ctx=br.new_context(viewport={'width':360,'height':740}); ctx.route('**/peerjs*',lambda r:r.abort()); ctx.add_init_script(MOCK)
    def mk(name):
        pg=ctx.new_page(); pg.errs=[]; pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.set_default_timeout(8000)
        pg.add_init_script("window.CR_ZOOM=0;window.CR_PING_MS=700;window.CR_AWAY_MS=9000;"+extra+"if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('ad-console',JSON.stringify({tier:'expert',load:false,name:%s,sound:false,fast:true,seen:true}))}"%json.dumps(name)); pg.goto(B); go(pg); return pg
    def online(pg):
        pg.click('#netbox .cover'); pg.wait_for_timeout(500); pg.click('#net'); pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go'); pg.wait_for_timeout(1200)
    H=mk(host_name); online(H); G=mk(guest_name); return H,G,online
def join(G,online,H):
    online(G); G.click('#joinKey'); G.fill('#jcode',H.evaluate('AD.net.code')); G.fill('#jname',G.evaluate("JSON.parse(localStorage.getItem('ad-console')).name")); G.click('#jform button[type=submit]')
def begin(H,G):
    G.wait_for_selector('#rme'); G.click('#rme'); H.click('#rme'); H.wait_for_function("!document.querySelector('#wellR .start').classList.contains('locked')")
    H.click('#wellR .cover'); H.wait_for_timeout(450); H.click('#wellR .go'); H.wait_for_function('AD.net.on'); G.wait_for_function('AD.net.on')
def turn(H,G,i):
    q=H.evaluate('AD.net.q'); pg=H if H.evaluate('AD.net.L.cur')==0 else G; at(pg,'c',i)
    for p in(H,G): p.wait_for_function('AD.net.q>%d&&!AD.busy&&!AD.net.queue.length'%q)
same=lambda H,G:H.evaluate('JSON.stringify(AD.S)')==G.evaluate('JSON.stringify(AD.S)')

def B2(br):
    for a,b in[('You','Bob'),('Bob','You')]:
        H,G,online=room(br,a,b); join(G,online,H); begin(H,G)
        heads=[H.text_content('#turn'),G.text_content('#turn')]; ok(heads[0]=='Your turn' and heads[1]!='Your turn','B2 %s/%s: only the mover reads “Your turn” %s'%(a,b,heads))
        for i in(0,1,0): turn(H,G,i)
        H.wait_for_selector('#over:not([hidden])'); G.wait_for_selector('#over:not([hidden])'); r=[H.text_content('#oh'),G.text_content('#oh')]
        ok(r[0]=='You win' and r[1]!='You win','B2 %s/%s: only the winner reads “You win” %s'%(a,b,r)); H.context.close()
def N1(br):
    H,G,online=room(br,'Ann','Bob'); join(G,online,H); begin(H,G); turn(H,G,0); turn(H,G,29)
    G.reload(); go(G); G.wait_for_timeout(5000)
    ok(not H.evaluate('AD.net.L.out[1]') and H.evaluate('AD.net.L.win')<0 and G.evaluate('AD.net.on&&AD.net.me===1'),'N1 a reloaded guest gets the same seat back')
    if G.evaluate('AD.net.on'): turn(H,G,1); ok(same(H,G),'N1 and play goes on in step')
    G.click('#exit'); go(G); H.wait_for_function('AD.net.L.out[1]',timeout=4000); ok(True,'N1 Exit still gives the seat up at once'); H.context.close()
    H,G,online=room(br,'Ann','Bob'); join(G,online,H); begin(H,G); turn(H,G,0); turn(H,G,29); G.close(); H.wait_for_timeout(6000); early=H.evaluate('AD.net.L.out[1]')
    H.wait_for_function('AD.net.L.out[1]',timeout=15000); ok(not early,'N1 a guest who never returns is removed after the grace time, not before'); H.context.close()
def N2(br):
    H,G,online=room(br,'Ann','Bob'); join(G,online,H); begin(H,G); turn(H,G,0)
    for p in(G,H): p.evaluate("AD.net.peer.emit('error',{type:'network'});AD.net.peer.disconnect()")
    G.wait_for_timeout(2500); ok(G.evaluate('!!AD.net.on') and H.evaluate('!!AD.net.on'),'N2 losing the room server does not end a connected match')
    if G.evaluate('!!AD.net.on'): turn(H,G,29); turn(H,G,1); ok(same(H,G),'N2 moves still arrive once on both sides'); G.evaluate('AD.net.conn.close()'); G.wait_for_function('AD.net.conn&&AD.net.conn.open',timeout=8000); G.wait_for_timeout(600); ok(same(H,G) and not H.evaluate('AD.net.L.out[1]'),'N2 a real drop afterwards still rejoins')
    H.context.close()
def N3(br):
    H,G,online=room(br,'Ann','Bob','window.CR_JOIN_MS=2500;'); H.evaluate('window.__lat=1e7'); join(G,online,H); G.wait_for_timeout(5000)
    said=G.text_content('#pl') if G.is_visible('#pop') else ''; ok('Couldn’t reach' in said and G.evaluate('!AD.net.role'),'N3 a join that never answers ends with a message')
    if said: G.click('#pok'); ok(G.is_visible('#join') and len(G.input_value('#jcode'))==7,'N3 and offers the same code again')
    H.context.close()
def N4(br):
    H,G,online=room(br,'Ann','Bob'); join(G,online,H); G.wait_for_selector('#rme'); G.evaluate('window.__lat=1100'); G.wait_for_timeout(300); G.click('#rme')
    H.click('#online [data-sz] >> nth=-1'); H.wait_for_timeout(3000)
    ok(not H.evaluate('AD.net.seats[1].ready'),'N4 a “Ready” for the old setup does not count for the new one')
    G.evaluate('window.__lat=0'); G.wait_for_timeout(2000); G.click('#rme'); H.wait_for_function('AD.net.seats[1].ready',timeout=8000); ok(True,'N4 a fresh “Ready” does'); H.context.close()
def N7(br):
    H,G,online=room(br,'Ann','Bob'); join(G,online,H); begin(H,G); turn(H,G,0); was=H.evaluate('JSON.stringify(AD.net.L)')
    for m,old in[("{t:'place',i:3.5}",0),("{t:'place',i:'3'}",0),("{t:'place',i:3}",1)]:
        G.evaluate('AD.net.conn.send({t:"move",rev:AD.net.rev-%d,q:AD.net.q,m:%s})'%(old,m))
    H.wait_for_timeout(800); ok(H.evaluate('JSON.stringify(AD.net.L)')==was,'N7 malformed moves and moves from an earlier game are not committed'); H.context.close()

def H1(br):  # Health bar chosen, Glow off: a reload must not switch Numbers on beside it
    pg=page(br,{'bar':True,'num':False,'glow':False}); pg.reload(); go(pg)
    pg.click('#gear'); on=lambda t:pg.get_attribute('[data-t=%s]'%t,'aria-checked')=='true'
    ok(on('bar') and not on('num') and not on('glow'),'H1 the health bar stays the countdown after a reload'); pg.context.close()
def H2(br):  # a bar is only drawn where it fits inside its cell, on a small screen too
    for board,size in[('mix',[21,45678]),('mix',[15,45678]),('tri',[10,0]),('pent',[7,8])]:
        pg=page(br,{'bar':True,'board':board,'boards':{board:size}},w=320,h=540); start(pg)
        out=pg.evaluate("""(()=>{const B=AD.B,px=1,bad=[];for(let i=0;i<B.N;i++)for(let n=1;n<8;n++){const v=AD.barSpot(i,n,9);if(!v)continue;const P=B.poly[i];
          const inside=(x,y)=>{let c=false;for(let a=0,b=P.length-1;a<P.length;b=a++)if((P[a][1]>y)!==(P[b][1]>y)&&x<(P[b][0]-P[a][0])*(y-P[a][1])/(P[b][1]-P[a][1])+P[a][0])c=!c;return c;};
          for(const a of[-1,1])for(const b of[-1,1])if(!inside(v.x+a*v.w/2,v.y+b*v.h/2))bad.push([i,n]);}return bad.length;})()""")
        ok(out==0 and not pg.errs,'H2 no bar crosses a cell edge, %s %d (%d do)'%(board,size[0],out)); pg.context.close()

with sync_playwright() as p:
    br=p.chromium.launch()
    for f in[G1,A1,A2,A3,A4,A5,B2,N1,N2,N3,N4,N7,R3,R4,R6,R8,H1,H2]:
        try: f(br)
        except Exception as e: ok(False,f.__name__+' stopped: '+str(e).split('\n')[0])
    for c in br.contexts: c.close()
print('%d failed'%len(bad)); sys.exit(1 if bad else 0)
