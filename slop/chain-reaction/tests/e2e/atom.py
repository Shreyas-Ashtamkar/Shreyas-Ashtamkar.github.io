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
    br=p.chromium.launch();ctx=br.new_context(viewport={'width':390,'height':760})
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
    A.click('#core');A.wait_for_timeout(500)
    ok('core without a mode does not start',vis(A,'#menu') and A.inner_text('#atHint').lower().startswith('pick'))
    ok('idle core is grey and asks for a mode',not A.evaluate("document.getElementById('core').classList.contains('go')") and A.inner_text('#coreT').lower()=='pick a mode')
    # --- VS CPU
    A.click('.atom.mode[data-m=ai]')
    ok('unpicked mode label contrast >= 4.5:1',contrast(A,'.atom.mode[data-m=local] em')>=4.5)
    ok('ai atom selected + pressed',A.get_attribute('.atom.mode[data-m=ai]','aria-pressed')=='true' and A.evaluate("CR.cfg.mode")=='ai')
    ok('ai dials: players, level, grid',dials(A)=='n,level,grid')
    ok('core is live',A.evaluate("document.getElementById('core').classList.contains('go')") and A.inner_text('#coreT').lower()=='start')
    A.wait_for_timeout(700)
    ok('options branch out above VS CPU (no scrolling)',A.evaluate("""(()=>{const a=document.querySelector('.atom.mode[data-m=ai]').getBoundingClientRect();
      return [...document.querySelectorAll('#atRods .dial')].every(d=>{const r=d.getBoundingClientRect();return r.top<a.top&&r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth;});})()"""))
    ok('branch is bonded to its atom',A.locator('#bonds line').count()==3)
    ok('reactor glides away from the branch',A.evaluate("parseFloat(getComputedStyle(document.getElementById('reactor')).getPropertyValue('--py'))")>0)
    A.click('#atRods [data-k=n]');A.click('#atRods [data-k=n]')
    ok('players dial adds orbs -> 4',A.evaluate("CR.cfg.n")==4 and A.locator('#atRods [data-k=n] .o').count()==4)
    A.click('#atRods [data-k=n]')
    ok('critical mass bursts back to 2',A.evaluate("CR.cfg.n")==2 and A.locator('.spark').count()>0)
    A.locator('#atRods [data-k=n]').focus();A.keyboard.press('ArrowUp')
    ok('arrow up steps players',A.evaluate("CR.cfg.n")==3 and A.evaluate("document.activeElement.dataset.k")=='n')
    A.keyboard.press('ArrowDown');A.keyboard.press('ArrowDown')
    ok('arrow down stops at the minimum (no wrap)',A.evaluate("CR.cfg.n")==2)
    A.click('#atRods [data-k=level]')
    ok('level dial medium -> hard',A.evaluate("CR.cfg.level")=='hard')
    for _ in range(2): A.click('#atRods [data-k=grid]')  # m -> l -> custom
    ok('grid dial reaches custom, steppers show',A.evaluate("CR.cfg.grid")=='x' and vis(A,'#fCustom #custom'))
    A.click('#custom button[data-k=cols][data-d="1"]')
    ok('custom cols stepper works in atom face',A.evaluate("CR.cfg.cols")==7 and '7×9' in A.inner_text('#atRods'))
    # sync with classic face
    A.click('#tClassic');A.wait_for_timeout(300)
    ok('toggle -> classic card',vis(A,'#mClassic') and not vis(A,'#atomm') and A.get_attribute('#tClassic','aria-checked')=='true')
    ok('classic shows the same choices',A.evaluate("document.querySelector('#sMode .sel').dataset.v")=='ai' and A.evaluate("document.querySelector('#sL .sel').dataset.v")=='hard' and vis(A,'#rowGrid #custom'))
    ok('background stops in classic',not A.evaluate("CR.Bg.running"))
    A.reload(wait_until='load');A.wait_for_timeout(250)
    ok('classic choice remembered after reload',vis(A,'#mClassic') and not vis(A,'#atomm'))
    A.click('#tClassic');A.wait_for_timeout(300)
    ok('toggle back -> atomic, remembered as atom',vis(A,'#atomm') and A.evaluate("CR.settings.menu")=='atom')
    # --- start a CPU game from the core
    A.click('.atom.mode[data-m=ai]');A.click('#core');A.wait_for_timeout(900)
    ok('core starts a CPU game',not vis(A,'#menu') and A.evaluate("CR.cfg.cpu")==1 and A.locator('.cell').count()==6*9)  # menu picks reset on reload, so default 6x9
    ok('background paused during play',not A.evaluate("CR.Bg.running"))
    A.locator('.cell').nth(0).click();A.wait_for_timeout(2500)
    ok('CPU answers',A.evaluate("CR.S.moves")>=2)
    A.click('#bMenu');A.click('#bAskYes');A.wait_for_timeout(300)
    ok('Menu returns to atomic face, background resumes',vis(A,'#atomm') and A.evaluate("CR.Bg.running"))
    # --- choices are frozen while the core detonates
    A.click('.atom.mode[data-m=local]');A.evaluate("document.getElementById('core').click()")
    A.evaluate("document.querySelector('.atom.mode[data-m=ai]').click();document.querySelector('#atRods [data-k=n]')?.click()")
    ok('mode/dials locked during detonation',A.evaluate("CR.cfg.mode")=='friends' and A.evaluate("CR.cfg.where")=='local')
    A.wait_for_selector('#menu',state='hidden')
    ok('launched what was chosen at tap time',A.evaluate("CR.cfg.cpu")==0 and not A.evaluate("document.getElementById('atomm').inert"))
    A.click('#bMenu');A.click('#bAskYes') if vis(A,'#bAskYes') else None;A.wait_for_timeout(300)
    # --- tapping the picked mode folds its branch back
    ok('last pick is kept on return',A.get_attribute('.atom.mode[data-m=local]','aria-pressed')=='true')
    A.click('.atom.mode[data-m=local]');A.wait_for_timeout(300)
    ok('fold back: no mode, no branch, core grey',A.evaluate("CR.cfg.mode") is None and A.locator('#atRods .rod').count()==0 and A.locator('#bonds line').count()==0 and A.inner_text('#coreT').lower()=='pick a mode')
    # --- pass n play
    A.click('.atom.mode[data-m=local]')
    ok('local dials: players, grid',dials(A)=='n,grid')
    A.click('#atRods [data-k=n]');A.click('#core');A.wait_for_timeout(800)
    ok('pass n play with 3',A.evaluate("CR.S.n")==3 and A.evaluate("CR.cfg.cpu")==0)
    A.click('#bMenu');A.click('#bAskYes') if vis(A,'#bAskYes') else None;A.wait_for_timeout(300)
    # --- online host / join through the atom face
    H=mk(ctx,'Ann');G=mk(ctx,'Bob')
    H.click('.atom.mode[data-m=online]')
    ok('online: core waits for host/join',not H.evaluate("document.getElementById('core').classList.contains('go')") and vis(H,'#atRole [data-role=host]') and H.inner_text('#coreT').lower()=='host or join')
    ok('online menu asks for no name or code up front',not vis(H,'#fName') and not vis(H,'#fCcode'))
    H.click('#core');ok('core nudges role choice',H.locator('#atRole.nudge').count()==1)
    H.wait_for_timeout(500);H.click('#atRole [data-role=host]');H.wait_for_selector('#lobby',state='visible',timeout=4000)
    ok('host goes straight to the lobby',vis(H,'#lobby') and not vis(H,'#menu'))
    H.wait_for_function("!CR.net.boot",timeout=4000)
    code=H.inner_text('#lbCodeV')
    ok('room is live with a generated code',len(code)==5 and H.evaluate("document.getElementById('lobby').classList.contains('live')") and H.evaluate("location.hash")=='#'+code)
    ok('host sees power + restart icons',vis(H,'#bPower') and vis(H,'#bReboot') and H.get_attribute('#bPower','aria-label')=='Stop the room')
    ok('room options in the lobby: friends, cpu, grid',H.evaluate("[...document.querySelectorAll('#lbRods [data-k]')].map(b=>b.dataset.k).join()")=='fr,ai,grid')
    H.click('#lbRods [data-k=ai]')
    ok('cpu seat adds level dial + AI seat',H.evaluate("[...document.querySelectorAll('#lbRods [data-k]')].map(b=>b.dataset.k).join()")=='fr,ai,level,grid' and 'CPU 1' in H.inner_text('#lbSeats'))
    H.click('#lbRods [data-k=ai]');H.click('#lbRods [data-k=ai]')
    ok('cpu wraps back to 0',H.evaluate("CR.net.aiN")==0)
    # edit the code, restart with it
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('ab');H.keyboard.press('Enter');H.wait_for_timeout(150)
    ok('a too-short code is reported even while the room is live','3–10' in H.inner_text('#lbMsg') and H.evaluate("!CR.net.down&&!CR.net.boot"))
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
    ok('core lights up with a code',G.evaluate("document.getElementById('core').classList.contains('go')") and G.inner_text('#coreT').lower()=='join')
    G.click('#core');H.wait_for_timeout(1500)
    ok('guest reaches the lobby',vis(G,'#lobby') and H.locator('#lbSeats li').count()==2)
    ok('guest sees options read-only, no server icons',G.locator('#lbRods [data-k]:disabled').count()==3 and not vis(G,'#lbCtl') and G.get_attribute('#lbCodeV','contenteditable') is None)
    H.click('#lbRods [data-k=ai]');H.wait_for_timeout(300)
    ok('guest sees the CPU level too (read-only)',G.evaluate("[...document.querySelectorAll('#lbRods [data-k]')].map(b=>b.dataset.k).join()")=='fr,ai,level,grid' and 'medium' in G.inner_text('#lbRods').lower())
    H.click('#lbRods [data-k=ai]');H.click('#lbRods [data-k=ai]');H.wait_for_timeout(200)
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('DRAFT9');H.locator('#lbName').focus()
    G.fill('#lbName','Bobby');H.wait_for_timeout(400)
    ok('name edited in the lobby reaches the host',H.evaluate("CR.net.names[1]")=='Bobby')
    ok('an edited room code survives other lobby updates',H.inner_text('#lbCodeV')=='DRAFT9' and H.evaluate("document.getElementById('bReboot').classList.contains('due')"))
    H.click('#lbCodeV');H.keyboard.press('Control+A');H.keyboard.type('ATOM7');H.locator('#lbName').focus();H.wait_for_timeout(100)
    ok('typing the live code back clears the restart hint',not H.evaluate("document.getElementById('bReboot').classList.contains('due')"))
    for _ in range(4):
        if H.evaluate("CR.cfg.grid")=='x': break
        H.click('#lbRods [data-k=grid]')
    ok('custom grid shows size steppers in the lobby',H.evaluate("CR.cfg.grid")=='x' and vis(H,'#lbCustom'))
    H.click('#lbCustom [data-k=cols][data-d="1"]');H.wait_for_timeout(300)
    ok('custom size reaches the guest',G.evaluate("CR.net.C")==H.evaluate("CR.cfg.cols") and G.evaluate("CR.net.R")==H.evaluate("CR.cfg.rows"))
    H.click('#lbRods [data-k=grid]');H.wait_for_timeout(200)
    ok('steppers hide again off custom',not vis(H,'#lbCustom'))
    H.click('#bReady');G.click('#bReady');H.wait_for_timeout(300)
    H.click('#lbRods [data-k=grid]');H.wait_for_timeout(300)
    ok('changing an option resets Ready and updates the guest',not H.evaluate("CR.net.lob.ready.some(Boolean)") and G.evaluate("[CR.net.R,CR.net.C]")==H.evaluate("[CR.net.R,CR.net.C]"))
    H.click('#bReady');G.click('#bReady');H.wait_for_timeout(2000)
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
    Lt=br.new_page(viewport={'width':390,'height':760});Lt.route('**/peerjs*',lambda r:r.abort())
    Lt.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({look:'light'}))");Lt.goto(B,wait_until='load');Lt.wait_for_timeout(200)
    Lt.click('.atom.mode[data-m=ai]');Lt.wait_for_timeout(700)  # let the branch finish growing in
    ok('light: toggle + labels + captions >= 4.5:1',all(contrast(Lt,s)>=4.5 for s in ['#tClassic','.atom.mode[data-m=local] em','#atRods .cap span','#atHint']))
    ok('background running before reduce-motion change',Lt.evaluate("CR.Bg.running"))
    Lt.emulate_media(reduced_motion='reduce');Lt.wait_for_timeout(200)
    ok('turning on reduced motion stops the background',not Lt.evaluate("CR.Bg.running"))
    Lt.emulate_media(reduced_motion='no-preference');Lt.wait_for_timeout(200)
    ok('turning it off resumes it',Lt.evaluate("CR.Bg.running"))
    Lt.close()
    # --- reduced motion: static background, core still works
    rc=br.new_context(viewport={'width':390,'height':760},reduced_motion='reduce');rc.route('**/peerjs*',lambda r:r.abort())
    Rm=mk(rc)
    ok('reduced motion: background not animating',not Rm.evaluate("CR.Bg.running"))
    Rm.click('.atom.mode[data-m=ai]');Rm.click('#core');Rm.wait_for_timeout(300)
    ok('reduced motion: core starts immediately',not vis(Rm,'#menu') and Rm.locator('.spark').count()==0)
    # --- small + wide screens: every branch stays on screen, nothing spills sideways
    for w,h in [(320,568),(390,760),(1280,800)]:
        sp=br.new_page(viewport={'width':w,'height':h});sp.route('**/peerjs*',lambda r:r.abort());sp.goto(B,wait_until='load')
        for m,extra in [('ai',None),('local',None),('online','join')]:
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
