# Every lesson, played through the screen at phone size: each one unlocks the next.
import os,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/')
def ok(c,label):
    print(('OK  ' if c else 'BAD ')+label); c or sys.exit(1)
def at(pg,what,i):
    q=pg.evaluate("([w,i])=>{const r=document.getElementById('cv').getBoundingClientRect(),b=AD.B,p=w==='e'?b.edges[i]:b.pos[i],k=r.width/(b.W+24);return{x:r.left+(p.x+12)*k,y:r.top+(p.y+12)*k}}",[what,i])
    pg.mouse.click(q['x'],q['y'])
def idle(pg):
    pg.wait_for_function('!AD.busy',timeout=30000); pg.wait_for_timeout(30)
def do(pg,m):
    t=m['t']
    if t=='place': at(pg,'c',m['i'])
    elif t=='laser': pg.click('#lid'); pg.wait_for_timeout(420); pg.click('#beam' if m['d']>0 else '#minus'); at(pg,'c',m['i'])
    elif t=='ext': pg.click('#ext'); at(pg,'c',m['i'])
    else:
        rod=pg.evaluate('AD.S.w[%d]>0'%m['e']); pg.click('#graph'); at(pg,'e',m['e'])
        if rod:
            b='#rodplus' if m['d']>0 else '#rodminus'; pg.click(b); pg.click(b)
        elif pg.get_attribute('#graph','aria-pressed')=='true': pg.click('#graph')
    idle(pg)
with sync_playwright() as p:
    br=p.chromium.launch(); pg=br.new_page(viewport={'width':360,'height':740}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/peerjs*',lambda r:r.abort())
    pg.add_init_script("window.CR_ZOOM=0;window.CR_BOT_MS=50")
    pg.goto(B); pg.screenshot(path='/tmp/ad-l-menu.png')
    pg.evaluate("localStorage.setItem('ad-tuning',JSON.stringify({plasmaAbove:30}))"); pg.reload()
    pg.click('#learn'); ok(pg.locator('#llist .key').count()==12 and pg.locator('#llist .key:disabled').count()==11,'twelve lessons, only the first open'); pg.screenshot(path='/tmp/ad-l-list.png')
    pg.click('#llist .key >> nth=0')
    for k in range(12):
        ok(pg.is_visible('#brief') and pg.evaluate('AD.drill.k')==k,'lesson %d opens with its brief'%(k+1))
        ok(pg.evaluate('AD.RULES.plasmaAbove')==50,'lessons ignore developer options')
        if k in (4,8): pg.screenshot(path='/tmp/ad-l-brief%d.png'%(k+1))
        pg.click('#bok')
        if k in (0,4,7,8): pg.screenshot(path='/tmp/ad-l-%d.png'%(k+1))
        for m in pg.evaluate('AD.drill.T.L.sol.map(m=>AD.drill.T.real(m))'): do(pg,m)
        pg.wait_for_selector('#over',state='visible',timeout=10000)
        ok(pg.inner_text('#oh')=='Solved','lesson %d solved on screen (%s)'%(k+1,pg.inner_text('#oh')))
        if k<11: pg.click('#oagain')
    pg.click('#oback'); ok(pg.is_visible('#console') and pg.evaluate('AD.RULES.plasmaAbove')==30,'main menu, developer options back')
    pg.reload(); pg.click('#learn'); ok(pg.locator('#llist .key.done').count()==12 and pg.locator('#llist .key:disabled').count()==0,'progress is remembered')
    pg.click('#llist .key >> nth=1'); pg.click('#bok'); at(pg,'c',0); idle(pg); at(pg,'c',15); idle(pg)
    pg.wait_for_selector('#over',state='visible',timeout=10000); ok(pg.inner_text('#oh')=='Not yet' and pg.inner_text('#oagain')=='Try again','a miss offers another try')
    pg.click('#oagain'); pg.click('#bok'); pg.click('#undo'); ok(pg.is_visible('#brief'),'Goal shows the brief again'); pg.click('#bok'); pg.click('#exit'); ok(pg.is_visible('#console'),'exit to the menu')
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    if pg.is_visible('#pok'): pg.click('#pok')
    ok(pg.inner_text('#undo')=='Undo' and pg.evaluate('!AD.drill'),'a normal game is normal again')
    ok(not errs,'no page errors '+str(errs))
