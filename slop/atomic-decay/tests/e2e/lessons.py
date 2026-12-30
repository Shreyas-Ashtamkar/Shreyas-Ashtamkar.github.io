# Every lesson, played through the screen at phone size: each one unlocks the next.
import os,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/')
def go(pg):  # the landing page is the main menu; most checks happen on the console
    if pg.is_visible('#play'): pg.click('#play')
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
    elif t=='laser': pg.click('#lid'); pg.wait_for_timeout(420); pg.click('#beam'); m['d']<0 and pg.click('#beam'); at(pg,'c',m['i'])
    elif t=='ext': pg.click('#ext'); at(pg,'c',m['i'])
    else:
        rod=pg.evaluate('AD.S.w[%d]>0'%m['e']); [pg.click('#graph') for _ in range(3) if pg.get_attribute('#graph','data-mode')!=('plus' if m['d']>0 else 'minus')]; at(pg,'e',m['e'])
        if rod:
            pg.click('#rodplus' if m['d']>0 else '#rodminus')
        elif pg.get_attribute('#graph','aria-pressed')=='true': pg.click('#graph')
    idle(pg)
def brief(pg):  # read every step up to the goal, then Play
    while pg.is_visible('#brief'): pg.click('#bok')
with sync_playwright() as p:
    br=p.chromium.launch(); pg=br.new_page(viewport={'width':360,'height':740}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/peerjs*',lambda r:r.abort())
    pg.add_init_script("window.CR_ZOOM=0;window.CR_BOT_MS=50")
    pg.goto(B); go(pg); pg.screenshot(path='/tmp/ad-l-menu.png')
    pg.evaluate("localStorage.setItem('ad-tuning',JSON.stringify({plasmaAbove:45}))"); pg.reload(); go(pg)
    ok(pg.locator('.mark.locked').count()==0,'no level is locked')
    pg.click('.mark[data-lvl=mid]'); ok(pg.text_content('#tiername')=='Critical','the knob turns to any level')
    pg.click('#well .cover'); pg.wait_for_timeout(450); ok(pg.evaluate("document.querySelector('#well .start').classList.contains('open')"),'the cover opens without questions'); pg.click('#well .go'); ok(pg.is_visible('#setup') and 'Setting up reactor' in pg.text_content('#kh'),'Start sets up the reactor'); pg.screenshot(path='/tmp/ad-l-ask.png')
    ok(pg.locator('#setup .vessel canvas').count()==1 and pg.locator('#knever').count()==0,'the real board is behind the glass'); pg.mouse.click(180,20); ok(pg.is_hidden('#setup') and pg.is_visible('#game'),'a tap anywhere skips it')
    pg.click('#exit'); pg.evaluate('window.CR_SETUP_MS=1500'); pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go'); pg.wait_for_selector('#setup',state='hidden',timeout=4000); ok(pg.is_visible('#game'),'left alone, the game starts by itself')
    pg.click('#exit'); pg.evaluate('window.CR_SETUP_MS=5000'); pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go'); pg.keyboard.press('Escape'); ok(pg.is_hidden('#setup') and pg.is_visible('#console') and pg.is_hidden('#game'),'Escape goes back to the console')
    pg.reload(); go(pg); pg.click('.mark[data-lvl=novice]'); pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    ok(pg.locator('#setup button:visible').count()==1,'one button there'); pg.click('#kmanual'); ok(pg.is_visible('#book'),'How to play opens the manual'); pg.evaluate('window.CR_SETUP_MS=500'); pg.wait_for_timeout(5600); ok(pg.is_visible('#book') and pg.is_visible('#setup'),'the game waits for it'); pg.keyboard.press('Escape'); ok(pg.is_hidden('#setup') and pg.is_visible('#game'),'and opens when it closes'); pg.click('#exit'); pg.evaluate('window.CR_SETUP_MS=5000'); pg.click('#menu'); pg.click('#learn'); ok(pg.locator('#llist .key').count()==12 and pg.locator('#llist .key:disabled').count()==11,'its button opens the lessons: only the first open'); pg.screenshot(path='/tmp/ad-l-list.png')
    pg.click('#llist .key >> nth=0')
    for k in range(12):
        ok(pg.is_visible('#brief') and pg.evaluate('AD.drill.k')==k,'lesson %d opens with its brief'%(k+1))
        ok(pg.evaluate('AD.RULES.plasmaAbove')==40,'lessons ignore developer options')
        if k in (5,11): pg.screenshot(path='/tmp/ad-l-brief%d.png'%(k+1))
        # the card may never hide the board it talks about, and every step points at something real
        n=pg.evaluate('AD.drill.T.L.say.length'); ok(n>=2,'lesson %d has its steps'%(k+1))
        for i in range(n+1):
            ok(pg.text_content('#bh').endswith('%d of %d'%(i+1,n+1)),'step %d'%(i+1))
            hid=pg.evaluate("(()=>{const c=document.querySelector('#brief .card').getBoundingClientRect(),v=document.getElementById('cv').getBoundingClientRect();return Math.min(c.bottom-v.top,v.bottom-c.top)-12*v.width/(AD.B.W+24)})()"); ok(hid<=1,'lesson %d step %d leaves the board in view'%(k+1,i+1))
            if i==1: pg.click('#bback'); pg.click('#bok')
            pg.click('#bok')
        ok(pg.is_hidden('#brief') and pg.locator('.point').count()==0,'then the lesson starts, with no pointer left')
        if k in (0,5,9,11): pg.screenshot(path='/tmp/ad-l-%d.png'%(k+1))
        for m in pg.evaluate('AD.drill.T.L.sol.map(m=>AD.drill.T.real(m))'): do(pg,m)
        pg.wait_for_selector('#over',state='visible',timeout=10000)
        ok(pg.text_content('#oh')=='Solved','lesson %d solved on screen (%s)'%(k+1,pg.text_content('#oh')))
        if k==3: ok('covers Stable' in pg.text_content('#op'),'lesson 4 covers Stable')
        if k==11: ok('covers Meltdown' in pg.text_content('#op'),'lesson 12 covers Meltdown')
        if k==6: ok('covers Critical' in pg.text_content('#op'),'lesson 7 covers Critical')
        if k<11: pg.click('#oagain')
    pg.click('#oback'); ok(pg.is_visible('#console'),'console after a lesson'); go(pg); ok( pg.evaluate('AD.RULES.plasmaAbove')==45,'developer options back')
    pg.click('.mark[data-lvl=expert]'); pg.reload(); go(pg); pg.click('.mark[data-lvl=novice]')
    pg.reload(); pg.click('#learn'); ok(pg.locator('#llist .key.done').count()==12 and pg.locator('#llist .key:disabled').count()==0,'progress is remembered')
    pg.click('#llist .key >> nth=1'); brief(pg); at(pg,'c',0); idle(pg); at(pg,'c',15); idle(pg)
    pg.wait_for_selector('#over',state='visible',timeout=10000); ok(pg.text_content('#oh')=='Not yet' and pg.text_content('#oagain')=='Try again','a miss offers another try')
    ok(pg.is_hidden('#oshow'),'the first miss only gives a hint')
    pg.click('#oagain'); brief(pg); at(pg,'c',0); idle(pg); at(pg,'c',15); idle(pg); pg.wait_for_selector('#oshow',state='visible',timeout=10000)
    had=pg.evaluate("localStorage.getItem('ad-lessons')"); pg.click('#oshow'); pg.wait_for_selector('#over',state='hidden'); pg.wait_for_selector('#over',state='visible',timeout=10000)
    ok(pg.text_content('#oh')=='Now you try' and pg.evaluate("AD.S.c.every(c=>c.o!==1)") and had==pg.evaluate("localStorage.getItem('ad-lessons')"),'the second offers Show me, which plays the answer and leaves progress alone')
    pg.click('#oagain'); brief(pg); pg.click('#undo'); ok(pg.is_visible('#brief'),'Help shows the steps again'); brief(pg); pg.click('#exit'); ok(pg.is_visible('#console'),'exit to the console'); go(pg)
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    if pg.is_visible('#setup'): pg.mouse.click(8,8)
    ok(pg.text_content('#undo')=='Undo' and pg.evaluate('!AD.drill'),'a normal game is normal again')
    pg.click('#exit'); go(pg)
    pg.click('#gear'); pg.click('[data-t=load]'); pg.click('#sok'); pg.reload(); go(pg); pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go'); ok(pg.is_hidden('#setup') and pg.is_visible('#game'),'Loading screen off: straight in, and remembered')
    top=lambda:pg.evaluate("document.getElementById('cv').getBoundingClientRect().top"); y=top(); was=pg.is_visible('#tip'); pg.evaluate("document.getElementById('tip').hidden=true"); ok(was and top()==y,'the hint line never moves the board'); ok(pg.evaluate("document.getElementById('tip').classList.contains('still')"),'a short hint stands still'); pg.evaluate("document.getElementById('tip').hidden=false")
    pg.evaluate('window.CR_IDLE_MS=900'); pg.wait_for_timeout(300); ok(pg.is_visible('#tip') and pg.text_content('#tip span')=='Tap any empty cell','the hint line says what to do'); pg.wait_for_function("document.querySelector('#tip span').textContent==='Your turn!'",timeout=4000); ok(True,'and reminds after a quiet while')
    pg.wait_for_selector('#tip',state='hidden',timeout=8000); pg.wait_for_timeout(1500); ok(pg.is_hidden('#tip'),'once a turn'); at(pg,'c',0); pg.wait_for_function('!AD.busy&&AD.S.cur===0'); pg.wait_for_timeout(200); ok(pg.text_content('#tip span')=='Tap an empty cell or one of yours','then the next hint'); pg.click('#exit')
    pg.evaluate("localStorage.removeItem('ad-lessons')")
    pg.evaluate("localStorage.setItem('ad-lessons',JSON.stringify(['Count the sides']))")
    # out of a game with two bots: watch, or start again
    for choice in ['#owatch','#oagain']:
        pg.evaluate("localStorage.setItem('ad-console',JSON.stringify({tier:'novice',mode:'bot',bots:2,seen:true,sound:false,load:false}))"); pg.reload(); go(pg)
        pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go'); pg.wait_for_timeout(300)
        pg.evaluate("(()=>{const S=AD.G.fresh(3),put=(i,o)=>Object.assign(S.c[i],{o,n:1});S.moved=[1,1,1];put(0,1);put(1,0);put(29,2);AD.G.wake(S);S.c[0].t=1;AD.S=S;})()")
        at(pg,'c',1); pg.wait_for_selector('#owatch',state='visible',timeout=10000); q=pg.evaluate('JSON.stringify(AD.S)'); pg.wait_for_timeout(600)
        ok(pg.text_content('#oh')=='You’re out' and q==pg.evaluate('JSON.stringify(AD.S)'),'knocked out: the bots wait')
        if choice=='#owatch':
            pg.click(choice); pg.wait_for_function('s=>JSON.stringify(AD.S)!==s',arg=q,timeout=10000); ok(pg.is_hidden('#over') or pg.is_hidden('#owatch'),'watch lets the bots play on')
        else:
            pg.click(choice); ok(pg.is_hidden('#over') and pg.evaluate('AD.S.c.every(c=>!c.n)||AD.S.cur===0'),'new game starts')
    ok(not errs,'no page errors '+str(errs))
