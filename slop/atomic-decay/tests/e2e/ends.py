# Every way a game can end, in each mode, brings up the win card; its buttons do what they say.
import os,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def ok(c,label):
    print(('OK  ' if c else 'BAD ')+label); c or sys.exit(1)
# Each position is one tap (or laser, or rod-free move) from the end. Cells are on the 5x6 square board.
SETUP="""kind=>{const S=AD.G.fresh(2);S.moved=[3,3];const put=(i,o,n)=>Object.assign(S.c[i],{o,n});
 if(kind==='chain'){put(0,0,1);put(1,1,1);}
 if(kind==='laser'){put(0,0,1);put(1,1,1);S.ch[0]=[1,0];}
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
def over(pg): pg.wait_for_selector('#over',state='visible',timeout=9000); return pg.inner_text('#oh')
with sync_playwright() as p:
    br=p.chromium.launch(); errs=[]
    def page(ctx,name,extra):
        pg=ctx.new_page(); pg.on('pageerror',lambda e:errs.append(name+': '+str(e)))
        pg.add_init_script("window.CR_BOT_MS=50;window.CR_PING_MS=700;localStorage.setItem('ad-console',JSON.stringify(Object.assign({name:'%s',sound:false,fast:true,seen:true},%s)));"%(name,extra)); pg.goto(B); return pg
    for mode in('bot','human'):
        ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'%s'}"%mode); pg.route('**/peerjs*',lambda r:r.abort())
        pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
        for kind in MOVE:
            pg.evaluate("k=>{AD.S=(%s)(k)}"%SETUP,kind); act(pg,kind); title=over(pg)
            ok(pg.evaluate('AD.S.win')>=0 and ('Nobody' in title)==(kind=='floor'),mode+': '+kind+' ends with "'+title+'"')
            if kind=='chain': pg.screenshot(path='/tmp/ad-over-%s.png'%mode)
            pg.click('#oagain'); ok(pg.is_hidden('#over') and pg.evaluate('AD.S.turn===0&&AD.S.win<0'),mode+': play again restarts')
        pg.evaluate("k=>{AD.S=(%s)(k)}"%SETUP,'chain'); act(pg,'chain'); over(pg); pg.click('#oback')
        ok(pg.is_hidden('#game') and pg.get_attribute('#deck','data-at')==('left' if mode=='bot' else 'right'),mode+': back to its lobby')
        pg.screenshot(path='/tmp/ad-back-%s.png'%mode); ctx.close()
    # the laser wait shows on the cover, and Undo gives it back
    ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'human'}"); pg.route('**/peerjs*',lambda r:r.abort())
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    pg.evaluate("(()=>{const S=AD.G.fresh(2);S.moved=[3,3];[[0,0,1],[20,0,1],[29,1,1]].forEach(([i,o,n])=>Object.assign(S.c[i],{o,n}));S.ch[0]=[1,0];AD.S=S})()")
    pg.click('#lid'); pg.wait_for_timeout(400); pg.click('#beam'); tap(pg,0); pg.wait_for_function('!AD.busy&&AD.S.lw[0]===10')
    ok(pg.inner_text('#lid')=='Wait 10' and pg.locator('#lid').is_disabled(),'cover shows the moves left')
    pg.screenshot(path='/tmp/ad-wait.png'); pg.click('#undo'); ok(pg.evaluate('AD.S.lw[0]===0&&AD.S.ch[0][0]===1') and pg.inner_text('#lid')=='Lift','undo gives the laser back'); ctx.close()
    # three players: a knock-out gets a notice and play goes on (online endings are in online.py)
    ctx=br.new_context(viewport={'width':412,'height':775}); pg=page(ctx,'ann',"{mode:'human',people:3}"); pg.route('**/peerjs*',lambda r:r.abort())
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    pg.evaluate("(()=>{const S=AD.G.fresh(3);S.moved=[3,3,3];[[0,0,1],[1,1,1],[29,2,1]].forEach(([i,o,n])=>Object.assign(S.c[i],{o,n}));AD.S=S})()"); tap(pg,0)
    pg.wait_for_selector('#toast',state='visible'); ok('out' in pg.inner_text('#toast'),'knock-out notice: '+pg.inner_text('#toast'))
    pg.screenshot(path='/tmp/ad-out.png'); ok(pg.is_hidden('#over') and pg.evaluate('AD.S.win<0'),'play goes on'); br.close()
    ok(not errs,'no page errors '+str(errs[:3]))
