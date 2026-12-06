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
    # --- VS CPU
    A.click('.atom.mode[data-m=ai]')
    ok('unpicked mode label contrast >= 4.5:1',contrast(A,'.atom.mode[data-m=local] em')>=4.5)
    ok('ai atom selected + pressed',A.get_attribute('.atom.mode[data-m=ai]','aria-pressed')=='true' and A.evaluate("CR.cfg.mode")=='ai')
    ok('ai dials: players, level, grid',dials(A)=='n,level,grid')
    ok('core is live',A.evaluate("document.getElementById('core').classList.contains('go')") and A.inner_text('#coreT').lower()=='play')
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
    # --- pass n play
    A.click('.atom.mode[data-m=local]')
    ok('local dials: players, grid',dials(A)=='n,grid')
    A.click('#atRods [data-k=n]');A.click('#core');A.wait_for_timeout(800)
    ok('pass n play with 3',A.evaluate("CR.S.n")==3 and A.evaluate("CR.cfg.cpu")==0)
    A.click('#bMenu');A.click('#bAskYes') if vis(A,'#bAskYes') else None;A.wait_for_timeout(300)
    # --- online host / join through the atom face
    H=mk(ctx,'Ann');G=mk(ctx,'Bob')
    H.click('.atom.mode[data-m=online]')
    ok('online: core waits for host/join',not H.evaluate("document.getElementById('core').classList.contains('go')") and vis(H,'#atRole [data-role=host]') and vis(H,'#fName #pname'))
    H.click('#core');ok('core nudges role choice',H.locator('#atRole.nudge').count()==1)
    H.locator('#atRole [data-role=host]').focus();H.keyboard.press('Enter')
    ok('keyboard focus stays on chosen role',H.evaluate("document.activeElement.dataset.role")=='host')
    ok('host dials: friends, cpu, grid',dials(H)=='fr,ai,grid' and vis(H,'#fCcode #ccode'))
    H.click('#atRods [data-k=ai]')
    ok('cpu seat adds level dial',dials(H)=='fr,ai,level,grid' and H.evaluate("[CR.cfg.fr,CR.cfg.ai]")==[1,1])
    H.click('#atRods [data-k=fr]')
    ok('friends 2 (+1 cpu = 4 max)',H.evaluate("[CR.cfg.fr,CR.cfg.ai]")==[2,1])
    H.click('#atRods [data-k=fr]')
    ok('friends burst back to 1',H.evaluate("CR.cfg.fr")==1)
    H.click('#atRods [data-k=ai]')  # cpu 1 -> 2
    H.click('#atRods [data-k=ai]')  # wraps to 0
    ok('cpu wraps to 0, level dial gone',H.evaluate("CR.cfg.ai")==0 and dials(H)=='fr,ai,grid')
    H.fill('#ccode','atom7');H.click('#core');H.wait_for_selector('#lbCode b',timeout=4000)
    ok('host room opened with custom code',H.inner_text('#lbCode b')=='ATOM7' and vis(H,'#lobby'))
    G.click('.atom.mode[data-m=online]');G.click('#atRole [data-role=join]')
    ok('join focuses the code field',G.evaluate("document.activeElement.id")=='code')
    ok('core waits for a code',not G.evaluate("document.getElementById('core').classList.contains('go')"))
    G.fill('#code','nope1');G.press('#code','Enter');G.wait_for_timeout(1500)
    ok('bad code -> message shown inside atomic face',vis(G,'#atNet #netmsg') and 'not found' in G.inner_text('#netmsg').lower())
    G.fill('#code','atom7')
    ok('core lights up with a code',G.evaluate("document.getElementById('core').classList.contains('go')") and G.inner_text('#coreT').lower()=='join')
    G.click('#core');H.wait_for_timeout(1500)
    ok('guest reaches the lobby',vis(G,'#lobby') and H.locator('#lbSeats li').count()==2)
    H.click('#bReady');G.click('#bReady');H.wait_for_timeout(2000)
    ok('online game starts for both',not vis(H,'#lobby') and not vis(G,'#lobby') and H.evaluate("CR.net.started") and G.evaluate("CR.net.started"))
    # --- invite link lands in the atomic face with Online/Join picked and the code filled
    L=ctx.new_page();L.errs=[];L.on('pageerror',lambda e:L.errs.append(str(e)));L.goto(B+'#ZZZ99',wait_until='load');L.wait_for_timeout(1500)
    ok('invite link: online + join preselected',L.get_attribute('.atom.mode[data-m=online]','aria-pressed')=='true' and L.locator('#atRole [data-role=join].sel').count()==1)
    ok('invite link: code filled, status shown in atomic face',L.input_value('#fCode #code')=='ZZZ99' and 'not found' in L.inner_text('#atNet').lower())
    # --- light theme contrast and live reduced-motion change
    Lt=br.new_page(viewport={'width':390,'height':760});Lt.route('**/peerjs*',lambda r:r.abort())
    Lt.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({look:'light'}))");Lt.goto(B,wait_until='load');Lt.wait_for_timeout(200)
    Lt.click('.atom.mode[data-m=ai]')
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
    # --- small + wide screens: nothing spills sideways
    for w,h in [(320,568),(1280,800)]:
        sp=br.new_page(viewport={'width':w,'height':h});sp.route('**/peerjs*',lambda r:r.abort());sp.goto(B,wait_until='load')
        sp.click('.atom.mode[data-m=online]');sp.click('#atRole [data-role=host]');sp.click('#atRods [data-k=ai]')
        ok(f'{w}x{h}: no horizontal overflow',sp.evaluate("document.getElementById('menu').scrollWidth<=innerWidth"))
        ok(f'{w}x{h}: toggle reachable',sp.locator('#tClassic').is_visible())
        sp.close()
    errs=[e for pg in (A,H,G,L,Rm) for e in pg.errs]
    ok('no page errors',not errs)
    if errs: print(errs)
    br.close()
if bad:
    print(f'{len(bad)} atom checks FAILED:',bad);sys.exit(1)
print('all atom checks passed')
