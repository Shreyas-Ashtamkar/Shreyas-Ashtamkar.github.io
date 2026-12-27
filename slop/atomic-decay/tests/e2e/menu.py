import os,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
bad=[]
def ok(c,m):
    print(('OK  ' if c else 'BAD ')+m)
    if not c: bad.append(m)
with sync_playwright() as p:
    br=p.chromium.launch()
    for w,h in [(360,640),(420,800),(1280,720)]:
        ctx=br.new_context(viewport={'width':w,'height':h}); ctx.route('**/peerjs*',lambda r:r.abort())
        pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(B,wait_until='load'); print(f'== {w}x{h}')
        def at(scene,*sels):
            pg.wait_for_timeout(1900)
            boxes=[pg.locator(s).bounding_box() for s in sels]
            ok(pg.evaluate('CR.Menu.scene')==scene and all(b and b['x']>=0 and b['y']>=0 and b['x']+b['width']<=w+1 and b['y']+b['height']<=h+1 for b in boxes),f'{scene}: {" ".join(sels)} fully on screen')
        at('intake','#vSettings','#vPlay'); ok(not pg.locator('#bUp').is_visible(),'no Back on the first screen')
        wet=lambda:sorted(set(pg.evaluate("[...document.querySelectorAll('#pipes mask path.on')].map(p=>p.dataset.leg)")))
        ok(wet()==[],'pipes start empty')
        mid=pg.evaluate("(()=>{const a=document.querySelector('#vSettings svg').getBoundingClientRect(),v=document.querySelector('[data-at=intake]').getBoundingClientRect(),q=document.querySelector('#vPlay').getBoundingClientRect();return [Math.abs(a.x+a.width/2-v.x-v.width/2),q.y>a.bottom];})()")
        ok(mid[0]<2 and mid[1],'valve centred, Play under it')
        pg.click('#vSettings'); pg.wait_for_selector('#set',state='visible')
        ok([pg.locator(s).is_visible() for s in ['#sSpeed','#sRings','#tRelayUrl','#tSound','#sName']]==[True,True,True,False,False],'valve opens only speed, glow and relay')
        pg.click('#bSetDone')
        pg.click('#vPlay'); at('choose','[data-go=solo]','[data-go=multi]'); ok(wet()==['choose','in'],'water has run down to the two reactors')
        pg.click('[data-go=multi]'); at('multi','[data-go=pass]','[data-go=online]')
        pg.click('[data-go=online]'); at('online','#vHost','#code','#bJoin')
        pg.click('#bUp'); at('multi','[data-go=pass]')
        pg.click('[data-go=pass]'); at('pass','#vPass'); ok('online' not in wet(),'Pass n Play has its own vessel, the online pipe stays dry')
        pg.click('#vPass'); pg.wait_for_selector('#lobby',state='visible'); ok(pg.inner_text('#lbTitle').lower()=='pass n play','Pass n Play opens its lobby')
        pg.click('#bLeave'); at('pass','#vPass')
        pg.keyboard.press('Escape'); at('multi','[data-go=pass]'); pg.keyboard.press('Escape'); at('choose','[data-go=solo]')
        pg.click('[data-go=solo]'); at('solo','#vSolo'); pg.click('#vSolo'); pg.wait_for_selector('#menu',state='hidden')
        ok(pg.evaluate("[CR.G.mode,CR.S.n,CR.S.decay]")==['ai',2,3],'single player: one tap starts a game against a bot, with decay')
        pg.click('.cell >> nth=0'); pg.wait_for_timeout(200); pg.click('#bMenu'); pg.click('#bAskYes'); at('solo','#vSolo')
        pg.click('#bSet') if False else None
        ok(not errs,'no page errors %s'%errs); ctx.close()
    br.close()
if bad: sys.exit(1)
