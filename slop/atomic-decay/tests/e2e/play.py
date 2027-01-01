# Console, developer options, a bot game and pass and play, at phone size.
import os,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/')
# a developer switch: lift its cover, put the note away, flip it
def flick(pg,k): pg.click('.unit:has(#%s) .cap'%k); pg.click('#noteok') if pg.is_visible('#noteok') else None; pg.click('#'+k); pg.wait_for_selector('.unit.open',state='detached')
def go(pg):  # the landing page is the main menu; most checks happen on the console
    if pg.is_visible('#play'): pg.click('#play')
def dev(pg):  # developer options are behind the version line on the main menu
    if pg.is_visible('#menu'): pg.click('#menu')
    pg.click('#dev')
def ok(c,label):
    print(('OK  ' if c else 'BAD ')+label); c or sys.exit(1)
def tap(pg,i):
    q=pg.evaluate("(i=>{const r=document.getElementById('cv').getBoundingClientRect(),b=AD.B,M=12,k=r.width/(b.W+2*M);return{x:r.left+(b.pos[i].x+M)*k,y:r.top+(b.pos[i].y+M)*k}})(%d)"%i)
    pg.mouse.click(q['x'],q['y'])
def start(pg):
    pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go')
    if pg.is_visible('#setup'): pg.mouse.click(8,8)
with sync_playwright() as p:
    br=p.chromium.launch(); pg=br.new_page(viewport={'width':412,'height':775}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/peerjs*',lambda r:r.abort())
    pg.add_init_script("""window.CR_ZOOM=0;window.CR_BOT_MS=50;localStorage.setItem('ad-lessons',JSON.stringify(['Count the sides','Capture','Chain','Self burst','Hold your fire','Open the wall','Energizer','Reinforce','Pressure','Extinguisher','Delay','De-energizer']));""") # every level open
    pg.goto(B); ok(pg.is_visible('#land') and pg.is_hidden('#console'),'opens on the main menu'); pg.click('#how'); ok(pg.is_visible('#book'),'how to play opens the manual'); pg.click('.front'); pg.wait_for_selector('.front',state='detached'); ok(pg.locator('.paper h2').first.text_content()=='Contents','the cover lifts to the contents'); pg.keyboard.press('ArrowRight'); pg.wait_for_function("document.querySelectorAll('.leaf').length===1&&document.querySelector('.paper h2').textContent==='The goal'"); ok(True,'a page turns'); pg.keyboard.press('Escape'); ok(pg.is_hidden('#book'),'escape closes the manual'); pg.click('#credits'); ok(pg.is_visible('#credpop'),'credits'); pg.keyboard.press('Escape'); ok(pg.is_hidden('#credpop') and pg.get_attribute('#repo','href').startswith('https://github.com/'),'escape closes; repo link'); go(pg); ok(pg.locator('#console .port path').count()>0,'round window'); pg.click('#menu'); ok(pg.is_visible('#land'),'Menu goes back')
    pg.click('#histkey'); ok(pg.locator('#eras li').count()==4 and 'Unpublished' in pg.text_content('#histpop'),'history page'); pg.click('#hok'); pg.click('#credits'); pg.click('#seehist'); ok(pg.is_visible('#histpop') and pg.is_hidden('#credpop'),'credits lead to the history'); pg.keyboard.press('Escape'); ok(pg.is_hidden('#histpop'),'escape closes it')
    pg.wait_for_function('window.CR_TOY&&CR_TOY.rodIn',timeout=60000); ok(True,'menu reactor: the rod drops in by itself at high pressure'); pg.wait_for_function('!CR_TOY.rodIn&&CR_TOY.psi<40',timeout=30000); ok(True,'and rises once the pressure is down')
    pg.focus('.toyrod'); pg.keyboard.press('Enter'); ok(pg.get_attribute('.toyrod','aria-pressed')=='true','the rod can be pushed in by hand'); go(pg); pg.screenshot(path='/tmp/ad-console.png')
    dev(pg); ok(pg.locator('#dials .dial').count()==21 and pg.locator('#dials details[open]').count()==0 and not pg.locator('#dials .dial').first.is_visible(),'developer options open from the main menu, all groups closed')
    pg.click('#dials .group >> nth=0 >> summary >> nth=0'); pg.click('#dials .sub >> nth=0 >> summary')
    pg.locator('#dials .dial').nth(0).locator('[data-d="1"]').click(); ok(pg.evaluate("JSON.parse(localStorage.getItem('ad-tuning')).decayAfter")==1,'a change is saved'); pg.click('#treset'); (pg.click('#tok'), go(pg))
    # Stable is where it starts: nothing but the countdown, five turns of it
    ok(pg.get_attribute('#window','data-tier')=='novice' and pg.text_content('#tiername')=='Stable','starts on Stable'); start(pg); pg.wait_for_timeout(300)
    ok(pg.evaluate('[AD.B.opt.plasma,AD.B.opt.laser,AD.B.opt.rod,AD.G.turns()]')==[False,False,False,3] and pg.is_hidden('#gauge') and pg.is_hidden('#graph'),'novice: no plasma, powers or gauge, 3 turns'); pg.click('#exit'); go(pg)
    box=pg.locator('#knob').bounding_box(); cx,cy=box['x']+box['width']/2,box['y']+box['height']/2
    pg.mouse.move(cx,cy); pg.mouse.down(); pg.mouse.move(cx+50,cy+20,steps=5); pg.mouse.up(); ok(pg.text_content('#tiername')=='Meltdown','knob drags to Meltdown')
    pg.click('.mark[data-lvl=novice]'); ok(pg.text_content('#tiername')=='Stable','tapping a mark sets the level')
    pg.click('#knob'); ok(pg.text_content('#tiername')=='Critical','knob turns to Critical'); pg.screenshot(path='/tmp/ad-mid.png')
    pg.click('#knob'); start(pg); ok(pg.evaluate('[AD.B.opt.hard,AD.G.above(),AD.G.turns()]')==[True,40,2],'expert: its own plasma line'); pg.click('#exit'); go(pg); pg.screenshot(path='/tmp/ad-expert.png')
    pg.click('#knob'); ok(pg.text_content('#tiername')=='Stable','and round again'); pg.click('#knob')
    for board in ['sq','hex','pent']:
        pg.click('[data-b=%s]'%board); start(pg); pg.wait_for_timeout(200)
        if not (pg.is_visible('#game') and pg.evaluate('AD.B.type')==board): pg.screenshot(path='/tmp/ad-fail.png'); ok(False,'start did not open '+board)
        for turn in range(6):
            try: pg.wait_for_function('!AD.busy && (AD.S.cur===0||AD.S.win>=0)',timeout=20000)
            except Exception: print(board,turn,pg.evaluate("[AD.S.turn,AD.S.cur,AD.S.win,AD.busy,AD.S.out.join(),AD.S.c.map(c=>c.o+':'+c.n+':'+c.m).join(' ')]"),errs); pg.screenshot(path='/tmp/ad-fail.png'); raise
            if pg.evaluate('AD.S.win>=0'): break
            i=pg.evaluate("AD.S.c.map((c,i)=>i).find(i=>AD.G.legal(AD.S,{t:'place',i}))"); n=pg.evaluate('AD.S.turn'); tap(pg,i); pg.wait_for_function('AD.S.turn>%d||AD.S.win>=0'%n,timeout=20000)
        pg.wait_for_function('!AD.busy',timeout=20000)
        ok('thinking' not in pg.inner_text('#game').lower(),board+': bot game plays, no "thinking"')
        pg.screenshot(path='/tmp/ad-%s.png'%board); 
        if pg.evaluate('AD.S.win>=0'): pg.wait_for_selector('#over',state='visible'); pg.click('#oback'); go(pg)  # a bot can win inside six turns
        else: pg.click('#exit'); go(pg)
    pg.click('.mark[data-lvl=expert]'); pg.click('[data-b=sq]'); pg.click('#mHuman'); start(pg)
    pg.evaluate("(()=>{const S=AD.G.fresh(2);S.moved=[3,3];S.ch=[[1,1],[1,1]];S.lw=[0,0];Object.assign(S.c[0],{o:0,n:1});Object.assign(S.c[29],{o:1,n:1});AD.S=S})()")
    pg.evaluate("document.getElementById('beam').click()"); ok(pg.get_attribute('#beam','aria-pressed')=='false','Energizer cannot be armed with its cover shut')
    pg.click('#lid'); pg.wait_for_timeout(450); ok(pg.get_attribute('#beam','aria-pressed')=='false','first tap only opens the cover')
    pg.click('#beam'); ok(pg.get_attribute('#beam','aria-pressed')=='true','second tap arms'); tap(pg,0); pg.wait_for_function('!AD.busy'); ok(not pg.evaluate("document.querySelector('.launch').classList.contains('open')"),'cover shuts after firing')
    pg.evaluate("(()=>{const S=AD.G.fresh(2);S.moved=[3,3];S.ch=[[1,1],[1,1]];S.lw=[0,0];S.heat=80;Object.assign(S.c[0],{o:0,n:1});AD.S=S})()"); ok(pg.is_disabled('#graph') and not pg.is_disabled('#lid'),'above 75%: rods off, Energizer still there')
    # rods: tapping one offers + or −; the extinguisher clears a plasma tile
    def pos(e): return pg.evaluate("e=>{const r=document.getElementById('cv').getBoundingClientRect(),b=AD.B,k=r.width/(b.W+24),q=b.edges[e];return[r.left+(q.x+12)*k,r.top+(q.y+12)*k]}",e)
    pg.evaluate("(()=>{const S=AD.G.fresh(2);S.moved=[3,3];S.ch=[[1,1,2,1],[1,1,2,1]];Object.assign(S.c[12],{o:1,n:3});Object.assign(S.c[29],{o:0,n:1});S.w[AD.B.eid['12_13']]=1;S.c[20].m=5;AD.S=S})()")
    pg.click('#again'); pg.evaluate("(()=>{const S=AD.S;S.moved=[3,3];S.ch=[[1,1,2,1],[1,1,2,1]];Object.assign(S.c[12],{o:1,n:3});Object.assign(S.c[29],{o:0,n:1});S.w[AD.B.eid['12_13']]=1;S.c[20].m=5})()"); tap(pg,4); pg.wait_for_function('!AD.busy&&AD.S.cur===1'); tap(pg,25); pg.wait_for_function('!AD.busy&&AD.S.cur===0')
    pg.evaluate("AD.S=Object.assign(AD.S,{ch:[[1,1,2,1],[1,1,2,1]]})"); pg.click('#ext'); tap(pg,20); pg.wait_for_function('!AD.busy'); ok(pg.evaluate('AD.S.c[20].m===0&&AD.S.ch[0][2]===1&&AD.S.cur===0'),'extinguisher clears a tile and keeps the turn')
    pg.click('#again'); pg.evaluate("(()=>{const S=AD.S;S.moved=[3,3];S.ch=[[1,1,2,1],[1,1,2,1]];Object.assign(S.c[12],{o:1,n:3});S.w[AD.B.eid['12_13']]=1})()"); tap(pg,4); pg.wait_for_function('!AD.busy&&AD.S.cur===1'); tap(pg,25); pg.wait_for_function('!AD.busy&&AD.S.cur===0'); pg.evaluate("AD.S=Object.assign(AD.S,{ch:[[1,1,2,1],[1,1,2,1]]})")
    e=pg.evaluate("AD.B.eid['12_13']"); pg.click('#graph'); pg.mouse.click(*pos(e)); ok(pg.text_content('#rodplus')=='Reinforce?' and pg.is_hidden('#rodminus') and pg.evaluate('AD.S.r[%d]'%e)==0,'switch on +: tapping a rod asks to reinforce'); pg.screenshot(path='/tmp/ad-rod.png')
    mode=lambda:pg.get_attribute('#graph','data-mode'); pg.click('#graph') if mode()!='plus' else None; ok(mode()=='plus','first press: insert'); pg.click('#graph'); ok(mode()=='minus','second press: remove'); pg.mouse.click(*pos(e)); ok(pg.text_content('#rodminus')=='Remove?' and pg.is_hidden('#rodplus'),'remove asks first'); pg.click('#rodminus'); pg.wait_for_function('!AD.busy&&AD.S.cur===1'); ok(pg.evaluate('AD.S.w[%d]'%e)==0 and pg.evaluate('AD.S.ch[0][1]')==2,'rod removed, one gained, and that was the move'); pg.click('#undo')
    pg.evaluate("e=>{const S=AD.S;S.w[e]=1;S.used=false;AD.S=S}",e); [pg.click('#graph') for _ in range(3) if mode()!='plus']; pg.mouse.click(*pos(e)); pg.click('#rodplus'); pg.wait_for_function('!AD.busy&&AD.S.cur===1'); ok(pg.evaluate('AD.S.r[%d]'%e)==1,'reinforced, and that was the move')
    pg.click('#undo')
    pg.evaluate("AD.S=Object.assign(AD.S,{used:false,lw:[0,0],ch:[[1,1,2,1],[1,1,2,1]]})"); pg.click('#lid'); pg.wait_for_timeout(450); pg.click('#beam'); pg.click('#beam'); assert pg.text_content('#beamname')=='De-energizer'; tap(pg,12); pg.wait_for_function('!AD.busy'); ok(pg.evaluate('AD.S.c[12].n===0&&AD.S.c[12].m>0'),'De-energizer wipes the atom and leaves plasma'); pg.evaluate("(()=>{const S=AD.S;Object.assign(S.c[12],{o:1,n:2,m:0,t:-1});AD.S=S})()")
    pg.evaluate("AD.S=Object.assign(AD.S,{used:false,lw:[0,0],ch:[[1,1,2,1],[1,1,2,1]]})"); pg.click('#lid'); pg.wait_for_timeout(450); pg.click('#beam'); pg.screenshot(path='/tmp/ad-bays.png'); tap(pg,12); pg.wait_for_function('!AD.busy'); ok(pg.evaluate('AD.S.c[12].m>0'),'Energizer bursts an enemy atom')
    pg.wait_for_timeout(900); pg.screenshot(path='/tmp/ad-fade1.png'); pg.evaluate("AD.S.c.forEach(c=>c.m=0)"); pg.wait_for_timeout(400); pg.screenshot(path='/tmp/ad-fade2.png')
    pg.click('#exit'); go(pg); dev(pg); flick(pg,'betafuse'); flick(pg,'betalink'); (pg.click('#tok'), go(pg)); start(pg)
    pg.evaluate("(()=>{const S=AD.G.fresh(2);S.moved=[3,3];S.fz=[1,1];S.lk=[1,1];[[12,0,3],[0,0,1],[20,0,1],[29,1,1]].forEach(([i,o,n])=>Object.assign(S.c[i],{o,n}));AD.S=S})()")
    pg.click('#fuse'); tap(pg,12); pg.click('#fusepick [data-k="2"]'); pg.wait_for_function('!AD.busy'); ok(pg.evaluate('AD.S.c[12].t===2&&AD.S.c[12].f===1'),'fuse lit for 2 turns')
    pg.evaluate("AD.S=Object.assign(AD.S,{used:false})"); pg.click('#link'); tap(pg,0); tap(pg,20); pg.wait_for_function('!AD.busy'); ok(pg.evaluate('AD.S.links.length')==1,'two atoms coupled'); pg.screenshot(path='/tmp/ad-beta.png')
    ok(pg.is_hidden('[data-b=tri]'),'triangle is out of the normal setup')
    pg.click('#again'); tap(pg,0); pg.wait_for_function('!AD.busy&&AD.S.cur===1'); tap(pg,29); pg.wait_for_function('!AD.busy&&AD.S.cur===0')
    pg.click('#undo'); ok(pg.evaluate('AD.S.cur')==1 and pg.evaluate('AD.S.c[29].n')==0,'pass and play: undo steps back one move')
    pg.click('#again'); ok(pg.evaluate('AD.S.turn')==0,'restart'); pg.click('#exit'); go(pg)
    pg.click('#conf'); pg.wait_for_timeout(1000); ok(pg.is_visible('#seatsP .flap'),'configure slides to the lobby'); 
    ok('30 cells' in pg.text_content('#pass .pick .size'),'a phone starts at 30 cells')
    pg.locator('#pass .pick [data-sz][data-d="1"]').click(); ok('30 cells' in pg.text_content('#pass .pick .size'),'plus steps to the next grid, here the wider 30')
    pg.locator('#pass .pick [data-sz][data-d="1"]').click(); ok('32 cells' in pg.text_content('#pass .pick .size'),'then the next count up')
    bb=pg.locator('#pass .pick [data-sz][data-d="1"]').bounding_box(); pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2); pg.mouse.down(); pg.wait_for_timeout(1400); pg.mouse.up()
    held=int(pg.text_content('#pass .pick .size output').split()[0]); ok(held>=40,'holding plus runs ahead (%d)'%held); pg.wait_for_timeout(400); ok(int(pg.text_content('#pass .pick .size output').split()[0])==held,'and stops on release')
    pg.evaluate("document.querySelector('#pass .pick [data-sz][data-d=\"-1\"]').click()"); ok(int(pg.text_content('#pass .pick .size output').split()[0])<=held,'minus goes back')
    pg.locator('#right [data-save]').first.click(); pg.wait_for_timeout(1000)
    start(pg); n=pg.evaluate('AD.B.N'); ok(n>32 and pg.evaluate('AD.S.c.length')==n,'the game uses it'); ok(pg.evaluate("(()=>{const a=document.getElementById('cv').getBoundingClientRect();return a.width/(AD.B.W+24)*60})()")<=54,'board fits without oversized cells'); pg.click('#exit'); go(pg)
    # settings saved before the levels were renamed still load
    kept=pg.evaluate("localStorage['ad-console']"); pg.evaluate("localStorage.setItem('ad-console',JSON.stringify({tier:'mid',level:'critical',size:'custom',seen:true}))"); pg.reload(); go(pg)
    ok(pg.text_content('#tiername')=='Critical','old saved settings load under the new names'); pg.evaluate("k=>localStorage.setItem('ad-console',k)",kept); pg.reload(); go(pg)
    # every option sits on the setup panel itself, which covers the reactor
    pg.click('#conf'); pg.wait_for_timeout(1000); ok(pg.locator('#pass .types, #gridpop, [data-more]').count()==0,'no shapes and no second setup screen')
    ok(pg.evaluate("(()=>{const w=document.getElementById('window').getBoundingClientRect(),p=document.getElementById('right').getBoundingClientRect();return p.top<=w.top+1&&p.bottom>=w.bottom})()"),'the reactor is covered'); pg.screenshot(path='/tmp/ad-setup.png')
    t0=pg.text_content('#pass .pick [data-turns] >> nth=0 >> xpath=..'); ok('Decay after' in t0,'decay sits there too: '+t0)
    for k in ('plasma','laser','rod','ext'): 
        if pg.get_attribute('#pass [data-on=%s]'%k,'aria-checked')=='true': pg.click('#pass [data-on=%s]'%k)
    ok(pg.locator('[data-on=rush]').count()==0,'fast decay is gone'); pg.screenshot(path='/tmp/ad-lobby.png')
    was=pg.viewport_size; pg.set_viewport_size({'width':640,'height':360}); pg.wait_for_timeout(700)
    ok(pg.evaluate("[...document.querySelectorAll('#pass .key,#pass .tog,#pass .flap')].filter(e=>e.offsetParent).every(e=>{const r=e.getBoundingClientRect(),h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.top>=0&&r.bottom<=innerHeight&&h&&(e===h||e.contains(h))})"),'every control in reach on a sideways phone'); pg.set_viewport_size(was); pg.wait_for_timeout(700)
    # Configure opened from a scrolled-down console starts at its top
    pg.locator('#right [data-save]').first.click(); pg.wait_for_timeout(1000); pg.set_viewport_size({'width':640,'height':360}); pg.wait_for_timeout(700); was_at=pg.evaluate("(c=>{c.scrollTop=9999;return c.scrollTop})(document.getElementById('console'))"); pg.evaluate("document.getElementById('conf').click()"); pg.wait_for_timeout(1000)
    ok(was_at>0 and pg.evaluate("document.getElementById('console').scrollTop")==0 and pg.evaluate("(b=>b.top>=0&&b.bottom<=innerHeight)(document.querySelector('#right [data-save]').getBoundingClientRect())"),'Configure opens at its top on a sideways phone'); pg.set_viewport_size(was); pg.wait_for_timeout(700)
    pg.locator('#right [data-save]').first.click(); pg.wait_for_timeout(1000); start(pg); pg.wait_for_timeout(300)
    ok(pg.evaluate('[AD.B.opt.plasma,AD.B.opt.laser,AD.B.opt.rod]')==[False,False,False],'switches reach the game')
    ok(pg.is_hidden('#ext') and pg.is_hidden('#gauge') and pg.is_hidden('#beam') and pg.is_hidden('#graph'),'gauge and powers hidden'); pg.screenshot(path='/tmp/ad-plain.png'); pg.click('#exit'); go(pg)
    ok(pg.is_visible('#gear') and pg.locator('#console #dev').count()==0 and pg.get_attribute('#ver','href').endswith('RELEASES.md'),'console has settings, no developer options'); ok(pg.evaluate("['knobbox','netbox','boards'].map(k=>document.getElementById(k).getBoundingClientRect().top).every((y,i,a)=>!i||y>a[i-1])") and pg.text_content('#shapet')=='Cell shape' and pg.text_content('[data-b=hex] span')=='Hex','level, internet, cell shape, top to bottom'); ok(pg.evaluate("(()=>{const r=q=>document.querySelector(q).getBoundingClientRect(),n=r('#netbox'),c=r('#confbox'),h=r('#swap'),b=r('#boards'),w=r('#well');return c.left>=n.right&&h.left>=c.right&&w.left>=b.right&&['#mBot','#mHuman','#conf i','#well','[data-b=sq]'].every(q=>r(q).height<r('#knobbox').height&&r(q).width*r(q).height<r('#knobbox').width*r('#knobbox').height)})()"),'Internet, Configure, players in a row; the level panel is the biggest'); ok(pg.locator('#console .has .on').count()>0 and pg.evaluate("[...document.querySelectorAll('#mid button')].every(b=>!getComputedStyle(b).borderImageSource.includes('amber'))"),'yellow is for lamps only')
    pg.click('#netbox .cover'); pg.wait_for_timeout(300); pg.click('#net'); ok(pg.is_disabled('#conf'),'online is set up in the room'); pg.click('#net'); ok(not pg.is_disabled('#conf'),'and Configure is back')
    pg.wait_for_function('CR_TOY.rodIn',timeout=90000); ok('60' in pg.evaluate("document.querySelectorAll('#scene .rodin')[1].style.transform"),'console reactor: the graphite rod drops in by itself')
    pent=lambda:(dev(pg), flick(pg,'betapent'), (pg.click('#tok'), go(pg)))
    pent(); ok(pg.is_hidden('[data-b=pent]'),'a beta switched off is not shown'); pent(); ok(pg.is_visible('[data-b=pent]'),'and comes back')
    pg.reload(); go(pg); ok(pg.evaluate("document.getElementById('mHuman').getAttribute('aria-pressed')")=='true','settings remembered')
    ok(errs==[],'no page errors %s'%errs)
    # Each bot plays at its own level, also after Restart; a hard bot thinks in slices
    pg.close(); pg=br.new_page(viewport={'width':412,'height':915}); pg.on('pageerror',lambda e:errs.append(str(e))); pg.route('**/peerjs*',lambda r:r.abort())
    pg.add_init_script("""window.CR_ZOOM=0;window.CR_BOT_MS=50;localStorage.setItem('ad-console',JSON.stringify({seen:true,load:false,count:2,skill:['hard','easy','medium']}))""")
    pg.goto(B); go(pg); pg.evaluate("for(const i of[1,2])document.querySelector('#wBots [aria-label=More]').click()"); ok(pg.locator('#mid').get_by_text('Easy').count()==0 and pg.locator('#seatsL .skill').all_text_contents()==['Hard','Easy','Medium'],'bot levels sit in Configuration only'); ok(pg.evaluate("[...document.querySelectorAll('#seatsL .seat:has(.skill)')].every(s=>{const a=s.querySelector('.flap').getBoundingClientRect(),b=s.querySelector('.skill').getBoundingClientRect();return b.left>=a.right&&Math.abs(a.top+a.height/2-b.top-b.height/2)<4})"),'right of each name'); start(pg); pg.wait_for_function('window.AD&&AD.G&&!AD.busy')
    bots=3; want=['hard','easy','medium']
    spy="()=>{window.SK=[];if(window.spied)return;window.spied=1;const f=Worker.prototype.postMessage;Worker.prototype.postMessage=function(m,...a){SK.push([m.S.cur,m.skill]);return f.call(this,m,...a)}}"
    for again in (False,True):
        if again: pg.click('#again'); pg.wait_for_function('!AD.busy&&AD.S.turn===0')
        pg.evaluate(spy); tap(pg,0); pg.wait_for_function('SK.length>=%d&&!AD.busy&&AD.S.cur===0'%bots,timeout=20000)
        ok(pg.evaluate('SK')==[[i+1,k] for i,k in enumerate(want)],'bots play at their own level%s %s'%(' after Restart' if again else '',pg.evaluate('SK')))
    ok(errs==[],'no page errors %s'%errs)
    # Leaving while a bot thinks: nothing from the old game lands in the next one
    pg.evaluate('SK=[]'); tap(pg,0); pg.wait_for_function('SK.length>0'); pg.click('#exit'); go(pg); start(pg); pg.wait_for_timeout(1500); ok(pg.evaluate('AD.S.turn===0&&AD.S.cur===0'),'exit while a bot thinks: the next game is untouched')
    # Glow and Numbers: one of the two is always on
    pg.click('#gear2'); on=lambda k:pg.get_attribute('[data-t=%s]'%k,'aria-checked')=='true'
    pg.click('[data-t=glow]'); ok(not on('glow') and on('num'),'glow off turns numbers on'); pg.click('[data-t=num]'); ok(on('glow') and not on('num'),'numbers off turns glow on')
    ok(not pg.is_visible('[data-t=need]') and not on('need') and not on('bar'),'accessibility is folded and off'); pg.click('#access summary'); pg.click('[data-t=need]'); pg.click('[data-t=num]'); pg.click('[data-t=bar]')
    ok(on('need') and on('bar') and not on('num'),'a bar takes the place of the number'); pg.click('[data-t=num]'); ok(on('num') and not on('bar'),'and the other way round'); pg.click('[data-t=bar]'); pg.wait_for_timeout(300)
    ok(pg.evaluate("(o=>o.need&&o.bar&&!o.num)(JSON.parse(localStorage.getItem('ad-console')))"),'kept on this device'); pg.click('[data-t=bar]'); pg.click('[data-t=need]'); pg.click('#sok'); pg.click('#gear2'); ok(not pg.is_visible('[data-t=need]'),'folded again next time'); pg.click('#sok')
    # No worker: the bot still plays, in slices on the page
    q=br.new_page(viewport={'width':412,'height':915}); q.on('pageerror',lambda e:errs.append(str(e))); q.route('**/peerjs*',lambda r:r.abort())
    q.add_init_script("window.CR_ZOOM=0;window.CR_BOT_MS=50;delete window.Worker;window.Worker=undefined;localStorage.setItem('ad-console',JSON.stringify({seen:true,load:false,skill:['hard','hard','hard']}))")
    q.goto(B); go(q); start(q); q.wait_for_function('window.AD&&AD.G&&!AD.busy'); tap(q,0); q.wait_for_function('AD.S.turn>=2&&!AD.busy&&AD.S.cur===0',timeout=20000); ok(True,'without a worker the bot still plays'); q.close()
    # Screens too small to play on say so, and nothing can be pressed until they are big enough
    v=br.new_page(viewport={'width':412,'height':775}); v.on('pageerror',lambda e:errs.append(str(e))); v.route('**/peerjs*',lambda r:r.abort())
    v.add_init_script("window.CR_ZOOM=0;localStorage.setItem('ad-console',JSON.stringify({seen:true,nogate:true,size:'xl'}))"); v.goto(B); ok(v.is_hidden('#small'),'a phone is big enough')
    for w,h,small in((300,600,True),(360,500,True),(320,540,False),(740,360,False),(640,300,True)):
        v.set_viewport_size({'width':w,'height':h}); v.wait_for_timeout(150); ok(v.is_visible('#small')==small,'%dx%d %s'%(w,h,'is refused' if small else 'plays'))
    # A board too big for the screen can't be picked, and a saved one shrinks to what fits; every size is a cell count
    v.set_viewport_size({'width':320,'height':540}); go(v); v.wait_for_timeout(200); shown=int(v.text_content('#next').split('·')[-1].split()[0]); ok(shown<108,'a saved very large board shrinks on a small screen (%d cells)'%shown)
    start(v); v.wait_for_function('window.AD&&AD.B'); ok(v.evaluate('AD.B.N')==shown,'and Start launches the board it names'); v.close()
    # More players than a shape's corners is a small toast; a board with no safe start marks those players
    a=br.new_page(viewport={'width':360,'height':740}); a.on('pageerror',lambda e:errs.append(str(e))); a.route('**/peerjs*',lambda r:r.abort())
    a.add_init_script("window.CR_ZOOM=0;if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('ad-console',JSON.stringify({seen:true,nogate:true,load:false,board:'sq',boards:{sq:[4,5]},mode:'bot',bots:3}))}"); a.goto(B); go(a); a.wait_for_timeout(1300); ok(a.is_hidden('#shapetip') and a.is_hidden('#advise'),'four on squares needs no hint')
    a.click('#conf'); a.wait_for_timeout(1300); a.click('#wBots [aria-label=More]'); a.wait_for_selector('#shapetip:not([hidden])',timeout=5000)
    ok('5 players? Try' in a.text_content('#shapetip') and 'pentagon' in a.text_content('#shapetip') and a.locator('#shapetip svg').count()==1 ,'five on squares gets the shape toast: '+a.text_content('#shapetip'))
    top=lambda:a.evaluate("[...document.querySelectorAll('#seatsL .seat')].slice(0,3).map(e=>{const r=e.getBoundingClientRect();return r.top+':'+r.height}).join()"); was=top()
    ok(a.locator('#seatsL .warn').count()==1 and a.locator('#seatsL .seat >> nth=4').locator('.warn').is_visible(),'the fifth player on 20 cells is marked as soon as they are added'); a.wait_for_selector('#advise:not([hidden])'); say=a.text_content('#advsay'); ok('20 cells is too crowded for 5 players. Switch to ' in say and say.endswith(' cells?'),say); a.click('#advok'); a.click('#shapetip button'); ok(a.is_hidden('#shapetip'),'the tip closes by hand')
    for i in range(3): a.click('#wBots [aria-label=More]')
    a.wait_for_timeout(1400); ok(a.is_hidden('#advise') and a.locator('#seatsL .warn').count()==4,'once a session by itself; every player past the fourth is marked')
    a.click('#seatsL .warn >> nth=0'); ok(a.is_visible('#advise'),'the sign opens it')
    ok(a.evaluate("(()=>{const r=document.getElementById('advset').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&document.elementFromPoint(r.left+r.width/2,r.top+r.height/2).id==='advset'})()"),'the pop-up is on screen and on top')
    ok(a.evaluate("['brief','over','pop','advise','tune','join','learnpop','setup','credpop','histpop','setpop','book','small'].filter(i=>getComputedStyle(document.getElementById(i)).position!=='fixed').join()")=='','every dialog floats over the page')
    ok(top()==was,'player rows stay put as more are added: '+was+' / '+top())
    a.screenshot(path='/tmp/ad-advise.png'); a.click('#advok'); a.wait_for_timeout(300); a.screenshot(path='/tmp/ad-eight.png'); a.click('#seatsL .warn >> nth=0')
    a.click('#advset'); a.wait_for_timeout(600); ok(a.is_hidden('#advise') and a.locator('#seatsL .warn').count()==0 and int(a.text_content('#next').split('·')[-1].split()[0])>20,'Set picks a bigger board: '+a.text_content('#next'))
    a.close()
    # A saved setup that names a removed shape opens on squares
    a=br.new_page(viewport={'width':412,'height':775}); a.on('pageerror',lambda e:errs.append(str(e))); a.route('**/peerjs*',lambda r:r.abort())
    a.add_init_script("window.CR_ZOOM=0;localStorage.setItem('ad-console',JSON.stringify({seen:true,nogate:true,load:false,board:'oct',oct:true}))"); a.goto(B); go(a); ok(a.get_attribute('[data-b=sq]','aria-pressed')=='true' and a.locator('[data-b=oct],[data-b=hept]').count()==0,'a removed shape falls back to squares'); a.close()
    # The manual: closing and opening again while a page is still moving
    # the manual is a real pop-up: Tab stays in it, the menu behind is out of reach, reading moves on with the page
    pg.click('#exit'); pg.goto(B); pg.focus('#how'); pg.keyboard.press('Enter'); ok(pg.evaluate("document.getElementById('land').inert&&document.activeElement.className.includes('front')"),'manual: the menu behind is inert, focus on the cover')
    IN="document.getElementById('book').contains(document.activeElement)"
    pg.keyboard.press('Enter'); pg.wait_for_function("document.activeElement.tagName==='ARTICLE'"); ok(pg.evaluate("document.activeElement.getAttribute('aria-label')").startswith('Contents, page 1 of'),'manual: focus lands on the page')
    ok(all((pg.keyboard.press(k),pg.evaluate(IN))[1] for k in ['Shift+Tab']*3+['Tab']*45),'manual: Tab never leaves the book')
    pg.focus('.paper [data-go] >> nth=1'); pg.keyboard.press('Enter'); pg.wait_for_function("document.activeElement.tagName==='ARTICLE'&&document.activeElement.getAttribute('aria-label').startsWith('Bursting')",timeout=9000); ok(True,'manual: focus follows a jump')
    pg.focus('.bkeys button >> nth=2'); pg.keyboard.press('Enter'); pg.wait_for_function("document.querySelector('.bk .sr').textContent.startsWith('Decay, page')",timeout=5000); ok(pg.evaluate("document.activeElement.getAttribute('aria-label')")=='Next page','manual: the page is announced, focus stays on the key')
    pg.keyboard.press('Escape'); pg.wait_for_function("document.activeElement.id==='how'"); ok(not pg.evaluate("document.getElementById('land').inert"),'manual: closing gives focus back')
    # tabs: one tap to a section, from the closed cover too; Index goes back to the contents
    head="document.querySelector('.binder>.paper:not(.curl) h2').textContent"; pg.click('#how'); pg.wait_for_timeout(200); pg.click('.tab >> nth=3'); pg.wait_for_function("document.querySelectorAll('.leaf').length===1&&%s==='Lasers'"%head,timeout=9000); ok(pg.text_content('.tab.here')=='Powers','a tab lifts the cover and flips to its section')
    pg.click('.tab.index'); pg.wait_for_function("document.querySelectorAll('.leaf').length===1&&%s==='Contents'"%head,timeout=9000); ok(pg.text_content('.tab.here')=='Index','the Index tab flips back'); pg.keyboard.press('Escape')
    # the console's LCD says what Start will launch
    lcd=lambda:pg.text_content('#next'); go(pg); pg.click('#mBot'); a=lcd(); ok(a.startswith('1 bot · ') and 'Square' in a,'LCD: '+a)
    pg.click('#mHuman'); a=lcd(); ok(a.startswith('2 players · Square'),'LCD: '+a); pg.click('#boards [data-b=hex]') if pg.locator('#boards [data-b=hex]').count() else pg.click('#boards button >> nth=1'); a=lcd(); ok('Hex' in a,'LCD: '+a); pg.click('#boards button >> nth=0'); pg.click('#mBot')
    pg.click('#conf'); pg.wait_for_timeout(700); t=lcd(); pg.click('#seatsL .skill'); ok(lcd()==t and not any(k in t for k in('Easy','Medium','Hard')),'LCD leaves the bot level out: '+lcd()); pg.click('#left [data-save]'); pg.wait_for_timeout(700); pg.click('#menu')
    pg.click('#how'); pg.click('.front'); pg.keyboard.press('Escape'); pg.click('#how'); pg.wait_for_timeout(900)
    ok(pg.locator('.front').count()==1,'the cover of the new opening stays'); pg.click('.front'); pg.wait_for_selector('.front',state='detached')
    pg.click('.paper [data-go] >> nth=6'); pg.keyboard.press('Escape'); pg.click('#how'); pg.wait_for_timeout(2500); ok(pg.locator('.front').count()==1 and pg.locator('.leaf').count()==2,'a jump cut short leaves a clean book')
    pg.click('.front'); pg.wait_for_selector('.front',state='detached'); done="document.querySelectorAll('.leaf').length===1&&!document.querySelector('.curl')&&document.querySelector('.paper h2').textContent==='%s'"
    pg.click('.paper [data-go] >> nth=-1'); pg.wait_for_selector('.curl'); pg.wait_for_function(done%'A to Z',timeout=9000); ok(True,'a jump flips to the last page')
    pg.evaluate("document.querySelector('.paper [data-go]').dataset.go=0"); pg.click('.paper [data-go="0"]'); pg.wait_for_function(done%'Contents',timeout=9000); ok(True,'and all the way back')
    pg.set_viewport_size({'width':320,'height':568}); pg.wait_for_timeout(300); ok(pg.evaluate("(e=>e.getBoundingClientRect().width/e.offsetWidth)(document.querySelector('.paper'))")>=1,'small screens keep full-size text')
    ok(errs==[],'no page errors %s'%errs); br.close()
