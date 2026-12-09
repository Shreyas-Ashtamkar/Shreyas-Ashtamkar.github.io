"""Atomic menu (the default): mode atoms, dials, the core, the Classic-menu toggle, the background reaction,
and that it drives the same game/online flows as the classic card."""
import os,json,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
bad=[]
def ok(l,c):
    print(('OK  ' if c else 'BAD ')+l)
    if not c: bad.append(l)
def mk(ctx,name=None):
    pg=ctx.new_page();pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    if name: pg.add_init_script("if(!sessionStorage.getItem('__i')){sessionStorage.setItem('__i','1');localStorage.setItem('cr-settings',JSON.stringify({sound:false,speed:0.6,haptics:false,name:%s}));}window.CR_AWAY_MS=1500;"%json.dumps(name))
    pg.goto(B,wait_until='load');pg.wait_for_timeout(250);return pg
vis=lambda pg,s:pg.locator(s).is_visible()
CONTRAST='''(sel=>{const el=document.querySelector(sel),c=getComputedStyle(el);
  const rgb=v=>{const x=document.createElement('canvas').getContext('2d');x.fillStyle=v;x.fillRect(0,0,1,1);return [...x.getImageData(0,0,1,1).data].slice(0,3);};
  const L=a=>{const f=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4;};return .2126*f(a[0])+.7152*f(a[1])+.0722*f(a[2]);};
  let o=1;for(let e=el;e;e=e.parentElement)o*=+getComputedStyle(e).opacity;
  const bg=rgb(getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()),fg=rgb(c.color).map((v,i)=>v*o+bg[i]*(1-o));
  const a=L(fg),b=L(bg);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);})'''
contrast=lambda pg,s:pg.evaluate(CONTRAST+'(%s)'%json.dumps(s))
dials=lambda pg:pg.evaluate("[...document.querySelectorAll('#atRods [data-k]')].map(b=>b.dataset.k).join()")
with sync_playwright() as p:
    br=p.chromium.launch();ctx=br.new_context(viewport={'width':390,'height':760});ctx.add_init_script("window.CR_BOT_MS=250")
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    A=mk(ctx)  # fresh visitor: no saved settings
    # --- defaults
    ok('atomic menu is the default face',vis(A,'#atomm') and not vis(A,'#mClassic'))
    ok('classic toggle visible, off',vis(A,'#tClassic') and A.get_attribute('#tClassic','aria-checked')=='false')
    bb=A.locator('#tClassic').bounding_box()
    ok('toggle sits in the bottom-left corner',bb['x']<40 and bb['y']+bb['height']>760-60)
    ok('toggle is small but tappable (>=44px tall)',bb['height']>=44 and bb['width']<160)
    ok('toggle label contrast >= 4.5:1 (dark)',contrast(A,'#tClassic')>=4.5)
    ok('toggle overlaps nothing interactive',A.evaluate("""(()=>{const t=document.getElementById('tClassic').getBoundingClientRect();
      return [...document.querySelectorAll('#atomm button,#atomm input')].filter(e=>e.offsetParent).every(e=>{const r=e.getBoundingClientRect();return r.bottom<=t.top||r.top>=t.bottom||r.right<=t.left||r.left>=t.right;});})()"""))
    ok('background reaction running',A.evaluate("CR.Bg.running"))
    A.evaluate("CR.Bg.burst()")
    ok('background burst spawns particles',A.evaluate("CR.Bg.parts")>0)
    A.wait_for_timeout(6000)
    ok('background reaction settles (no runaway)',A.evaluate("CR.Bg.parts")<120)
    # --- core does nothing until a mode is picked
    ok('the core is decoration: it takes no taps or focus',A.evaluate("getComputedStyle(document.getElementById('core')).pointerEvents")=='none' and A.get_attribute('#core','tabindex')=='-1')
    ok('core without a mode does not start',vis(A,'#menu') and A.inner_text('#atHint').lower().startswith('pick'))
    ok('big Settings gear in the top corner',vis(A,'#aSet') and A.evaluate("(r=>r.top<90&&r.right>innerWidth-90&&r.width>=50)(document.getElementById('aSet').getBoundingClientRect())"))
    ok('mode atoms carry icons and no orbs',A.locator('.atom.mode .mi').count()==3 and A.locator('.atom.mode .orbs').count()==0)
    ok('icons vibrate, never spin',A.evaluate("getComputedStyle(document.querySelector('.atom.mode .mi')).animationName")=='hum')
    ok('menu is big on a phone',A.evaluate("document.getElementById('reactor').offsetWidth/innerWidth")>0.75)
    A.click('#aSet');A.wait_for_timeout(200)
    ok('Settings gear opens Settings with your name',vis(A,'#set') and vis(A,'#sName'))
    A.click('#bSetDone');A.wait_for_timeout(200)
    ok('idle core is grey and asks for a mode',not A.evaluate("document.getElementById('core').classList.contains('go')") and A.inner_text('#coreT').lower()=='pick a mode')
    # --- VS CPU: the atom opens its setup lobby (no branches in the menu any more)
    ok('unpicked mode label contrast >= 4.5:1',contrast(A,'.atom.mode[data-m=local] em')>=4.5)
    A.click('.atom.mode[data-m=bots]');A.wait_for_timeout(700)
    ok('Bots branches into You vs Bots and Bots vs Bots',A.evaluate("[...document.querySelectorAll('#atRole [data-role]')].map(b=>b.dataset.role).join()")=='ai,watch' and A.locator('#bonds line').count()==2)
    ok('core stays grey on the Bots branch',not A.evaluate("document.getElementById('core').classList.contains('go')"))
    ok('reactor glides down, away from the upward branch',A.evaluate("parseFloat(getComputedStyle(document.getElementById('reactor')).getPropertyValue('--py'))")>0)
    A.click('#atRole [data-role=ai]');A.wait_for_selector('#lobby',state='visible',timeout=3000)
    ok('You vs Bots opens its lobby',A.inner_text('#lbTitle').lower()=='you vs bots' and not vis(A,'#menu'))
    A.click('#bLeave');A.wait_for_timeout(300)
    ok('Back returns to the atomic menu',vis(A,'#atomm') and not vis(A,'#lobby'))
    # sync with classic face
    A.click('#tClassic');A.wait_for_timeout(300)
    ok('toggle -> classic card',vis(A,'#mClassic') and not vis(A,'#atomm') and A.get_attribute('#tClassic','aria-checked')=='true')
    ok('background stops in classic',not A.evaluate("CR.Bg.running"))
    A.reload(wait_until='load');A.wait_for_timeout(250)
    ok('classic choice remembered after reload',vis(A,'#mClassic') and not vis(A,'#atomm'))
    A.click('#tClassic');A.wait_for_timeout(300)
    ok('toggle back -> atomic, remembered as atom',vis(A,'#atomm') and A.evaluate("CR.settings.menu")=='atom')
    # --- start a CPU game from its lobby
    A.click('.atom.mode[data-m=bots]');A.wait_for_timeout(400)   # a reload above cleared the branch
    A.click('#atRole [data-role=ai]');A.click('#bGo');A.wait_for_timeout(900)
    ok('Start launches a CPU game',not vis(A,'#menu') and not vis(A,'#lobby') and A.evaluate("CR.G.mode")=='ai' and A.locator('.cell').count()==5*8)
    ok('background paused during play',not A.evaluate("CR.Bg.running"))
    A.locator('.cell').nth(0).click();A.wait_for_timeout(2500)
    ok('CPU answers',A.evaluate("CR.S.moves")>=2)
    A.click('#bMenu');A.click('#bAskYes');A.wait_for_timeout(300)
    ok('Menu returns to atomic face, background resumes',vis(A,'#atomm') and A.evaluate("CR.Bg.running"))
    ok('Bots branch is still open on return',A.evaluate("CR.cfg.branch")=='bots' and A.locator('#atRole [data-role=watch]').count()==1)
    # --- pass n play
    A.click('.atom.mode[data-m=local]');A.wait_for_selector('#lobby',state='visible',timeout=3000)
    ok('Pass n Play atom opens its lobby with + Player / + Bot',A.inner_text('#lbTitle').lower()=='pass n play' and vis(A,'#bAddH') and vis(A,'#bAddC'))
    A.click('#bAddH');A.click('#bGo');A.wait_for_timeout(800)
    ok('pass n play with 3 humans',A.evaluate("CR.S.n")==3 and A.evaluate("[0,1,2].every(p=>CR.G.seats[p].k==='h')"))
    A.click('#bMenu');A.click('#bAskYes') if vis(A,'#bAskYes') else None;A.wait_for_timeout(300)
    # --- online host / join through the atom face
    H=mk(ctx,'Ann');G=mk(ctx,'Bob')
    H.click('.atom.mode[data-m=online]')
    ok('online: core waits for host/join',not H.evaluate("document.getElementById('core').classList.contains('go')") and vis(H,'#atRole [data-role=host]') and H.inner_text('#coreT').lower()=='host or join')
    ok('online menu asks for no name or code up front',not vis(H,'#fName') and not vis(H,'#fCcode'))
    H.wait_for_timeout(500);H.click('#atRole [data-role=host]');H.wait_for_selector('#lobby',state='visible',timeout=4000)
    ok('host goes straight to the lobby',vis(H,'#lobby') and not vis(H,'#menu'))
    H.wait_for_function("!CR.net.boot",timeout=4000)
    code=H.inner_text('#lbCodeV')
    ok('room is live with a generated code',len(code)==5 and H.evaluate("document.getElementById('lobby').classList.contains('live')") and H.evaluate("location.hash")=='#'+code)
    ok('host sees power + restart icons',vis(H,'#bPower') and vis(H,'#bReboot') and H.get_attribute('#bPower','aria-label')=='Stop the room')
    ok('lobby: grid dial + host seat + Add CPU, Start disabled',H.locator('#lbRods [data-k=grid]').count()==1 and H.locator('#lbSeats li').count()==1 and vis(H,'#bAddC') and not vis(H,'#bAddH') and H.is_disabled('#bGo'))
    H.click('#bAddC')
    ok('+ Bot adds a bot row with its own level',H.locator('#lbSeats li.cpu').count()==1 and 'BOT 1' in H.inner_text('#lbSeats').upper() and H.inner_text('#lbSeats li.cpu .lvl').lower()=='medium')
    H.click('#lbSeats li.cpu [data-a=rm]')
    ok('CPU can be removed',H.locator('#lbSeats li.cpu').count()==0)
    # edit the code, restart with it
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('atom-7!')
    ok('code field keeps letters/digits only, restart lights up',H.inner_text('#lbCodeV')=='ATOM7' and H.evaluate("document.getElementById('bReboot').classList.contains('due')"))
    H.keyboard.press('Enter');H.wait_for_function("CR.net.code==='ATOM7'&&!CR.net.boot&&!!CR.net.peer",timeout=4000)
    ok('restart reopens the room with the new code',H.evaluate("location.hash")=='#ATOM7')
    G.click('.atom.mode[data-m=online]');G.wait_for_timeout(400);G.click('#atRole [data-role=join]');G.wait_for_timeout(500)
    ok('join focuses the code field next to Join',G.evaluate("document.activeElement.id")=='code' and vis(G,'#reactor #fCode'))
    ok('core waits for a code',not G.evaluate("document.getElementById('core').classList.contains('go')") and G.inner_text('#coreT').lower()=='enter code')
    G.fill('#code','nope1');G.press('#code','Enter');G.wait_for_timeout(1500)
    ok('bad code -> message shown inside atomic face',vis(G,'#atNet #netmsg') and 'not found' in G.inner_text('#netmsg').lower())
    G.fill('#code','atom7')
    ok('core lights up and the Join button wakes with a code',G.evaluate("document.getElementById('core').classList.contains('go')") and not G.is_disabled('#bJoinAt'))
    G.click('#bJoinAt');H.wait_for_timeout(1500)
    ok('guest reaches the lobby',vis(G,'#lobby') and H.locator('#lbSeats li').count()==2)
    ok('guest sees grid read-only, no server icons, no add buttons',G.locator('#lbRods [data-k=grid]:disabled').count()==1 and not vis(G,'#lbCtl') and not vis(G,'#lbAdd') and G.get_attribute('#lbCodeV','contenteditable') is None)
    H.click('#bAddC');H.wait_for_timeout(300)
    ok('guest sees the CPU and its level (read-only)',G.locator('#lbSeats li.cpu .lvl:disabled').count()==1 and 'medium' in G.inner_text('#lbSeats').lower())
    H.click('#lbSeats li.cpu [data-a=rm]');H.wait_for_timeout(200)
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('DRAFT9');H.locator('#bLbSet').focus()
    ok('no name box in the online lobby',G.locator('#lbSeats input').count()==0 and H.locator('#lbSeats input').count()==0)
    G.click('#bLbSet');G.fill('#sName','Bobby');G.click('#bName');G.wait_for_timeout(400)
    ok('Settings opens over the lobby and stays open through updates',vis(G,'#set') and vis(G,'#lobby'))
    ok('name saved in Settings reaches the host',H.evaluate("CR.net.names[1]")=='Bobby' and 'BOBBY' in H.inner_text('#lbSeats').upper())
    G.click('#bSetDone')
    ok('an edited room code survives other lobby updates',H.inner_text('#lbCodeV')=='DRAFT9' and H.evaluate("document.getElementById('bReboot').classList.contains('due')"))
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('ATOM7');H.locator('#bLbSet').focus();H.wait_for_timeout(100)
    ok('typing the live code back clears the restart hint',not H.evaluate("document.getElementById('bReboot').classList.contains('due')"))
    for _ in range(4):
        if H.evaluate("CR.setups.online.grid")=='x': break
        H.click('#lbRods [data-k=grid]')
    ok('custom grid shows size steppers in the lobby',H.evaluate("CR.setups.online.grid")=='x' and vis(H,'#lbCustom'))
    H.click('#lbCustom [data-k=cols][data-d="1"]');H.wait_for_timeout(300)
    ok('custom size reaches the guest',G.evaluate("CR.net.C")==H.evaluate("CR.setups.online.cols") and G.evaluate("CR.net.R")==H.evaluate("CR.setups.online.rows"))
    H.click('#lbRods [data-k=grid]');H.wait_for_timeout(200)
    ok('steppers hide again off custom',not vis(H,'#lbCustom'))
    G.click('#bReady');H.wait_for_timeout(300)
    ok('guest ready -> host Start lights up',not H.is_disabled('#bGo'))
    H.click('#lbRods [data-k=grid]');H.wait_for_timeout(300)
    ok('changing an option resets Ready and updates the guest',H.is_disabled('#bGo') and not G.evaluate("CR.net.lob.seats[1].r") and G.evaluate("[CR.net.R,CR.net.C]")==H.evaluate("[CR.net.R,CR.net.C]"))
    G.click('#bReady');H.wait_for_timeout(300);H.click('#bGo');H.wait_for_timeout(2000)
    ok('online game starts for both',not vis(H,'#lobby') and not vis(G,'#lobby') and H.evaluate("CR.net.started") and G.evaluate("CR.net.started"))
    # stop / start from the lobby
    S2=mk(ctx,'Sol');S2.click('.atom.mode[data-m=online]');S2.wait_for_timeout(400);S2.click('#atRole [data-role=host]');S2.wait_for_function("CR.net.isHost&&!CR.net.boot",timeout=4000)
    S2.click('#bPower');S2.wait_for_timeout(500)
    ok('stop: reactor offline, still in the lobby, start icon',S2.evaluate("CR.net.down") and vis(S2,'#lobby') and S2.get_attribute('#bPower','aria-label')=='Start the room' and S2.locator('#bReady').is_hidden())
    S2.click('#bPower');S2.wait_for_function("!CR.net.down&&!CR.net.boot&&!!CR.net.peer",timeout=4000)
    ok('start: room open again',S2.evaluate("document.getElementById('lobby').classList.contains('live')"))
    c2=S2.inner_text('#lbCodeV');S2.click('#bReboot');S2.wait_for_function("!CR.net.boot&&!!CR.net.peer",timeout=6000)
    ok('restart with the same code comes back live, not offline',S2.evaluate("[CR.net.code,CR.net.down]")==[c2,False])
    # --- invite link lands in the atomic face with Online/Join picked and the code filled
    L=ctx.new_page();L.errs=[];L.on('pageerror',lambda e:L.errs.append(str(e)));L.goto(B+'#ZZZ99',wait_until='load');L.wait_for_timeout(1500)
    ok('invite link: online + join preselected',L.get_attribute('.atom.mode[data-m=online]','aria-pressed')=='true' and L.locator('#atRole [data-role=join].sel').count()==1)
    ok('invite link: code filled, status shown in atomic face',L.input_value('#fCode #code')=='ZZZ99' and 'not found' in L.inner_text('#atNet').lower())
    # --- light theme contrast and live reduced-motion change
    Lt=br.new_page(viewport={'width':390,'height':760});Lt.add_init_script("window.CR_BOT_MS=250");Lt.route('**/peerjs*',lambda r:r.abort())
    Lt.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({look:'light'}))");Lt.goto(B,wait_until='load');Lt.wait_for_timeout(200)
    Lt.click('.atom.mode[data-m=online]');Lt.wait_for_timeout(700)  # let the branch finish growing in
    ok('light: toggle + labels + captions >= 4.5:1',all(contrast(Lt,s)>=4.5 for s in ['#tClassic','.atom.mode[data-m=local] em','#atRole .cap','#atHint']))
    ok('background running before reduce-motion change',Lt.evaluate("CR.Bg.running"))
    Lt.emulate_media(reduced_motion='reduce');Lt.wait_for_timeout(200)
    ok('turning on reduced motion stops the background',not Lt.evaluate("CR.Bg.running"))
    Lt.emulate_media(reduced_motion='no-preference');Lt.wait_for_timeout(200)
    ok('turning it off resumes it',Lt.evaluate("CR.Bg.running"))
    Lt.close()
    # --- reduced motion: static background, core still works
    rc=br.new_context(viewport={'width':390,'height':760},reduced_motion='reduce');rc.add_init_script("window.CR_BOT_MS=250");rc.route('**/peerjs*',lambda r:r.abort())
    Rm=mk(rc)
    ok('reduced motion: background not animating',not Rm.evaluate("CR.Bg.running"))
    Rm.click('.atom.mode[data-m=bots]');Rm.click('#atRole [data-role=ai]');Rm.wait_for_timeout(100)
    ok('reduced motion: mode opens its lobby immediately',vis(Rm,'#lobby') and not vis(Rm,'#menu'))
    Rm.click('#bGo');Rm.wait_for_timeout(300)
    ok('reduced motion: Start launches the game',not vis(Rm,'#lobby') and Rm.locator('.cell').count()>0)
    # --- small + wide screens: every branch stays on screen, nothing spills sideways
    for w,h in [(320,568),(390,760),(1280,800)]:
        sp=br.new_page(viewport={'width':w,'height':h});sp.add_init_script("window.CR_BOT_MS=250");sp.route('**/peerjs*',lambda r:r.abort());sp.goto(B,wait_until='load')
        for m,extra in [('bots',None),('online','join')]:
            sp.click(f'.atom.mode[data-m={m}]');sp.wait_for_timeout(250)
            if extra: sp.click(f'#atRole [data-role={extra}]')
            sp.wait_for_timeout(750)
            inside=sp.evaluate("""(()=>[...document.querySelectorAll('#reactor .atom,#atRole .dial,#atRods .dial,#fCode:not([hidden]) input')].every(e=>{const r=e.getBoundingClientRect();return r.left>=-2&&r.right<=innerWidth+2&&r.top>=-2&&r.bottom<=innerHeight+2;}))()""")
            ok(f'{w}x{h} {m}: every atom and branch on screen',inside)
            ok(f'{w}x{h} {m}: no horizontal overflow',sp.evaluate("document.getElementById('menu').scrollWidth<=innerWidth"))
        ok(f'{w}x{h}: toggle reachable',sp.locator('#tClassic').is_visible())
        sp.close()
    errs=[e for pg in (A,H,G,L,Rm,S2) for e in pg.errs]
    ok('no page errors',not errs)
    if errs: print(errs)
    br.close()
if bad:
    print(f'{len(bad)} atom checks FAILED:',bad);sys.exit(1)
print('all atom checks passed')
