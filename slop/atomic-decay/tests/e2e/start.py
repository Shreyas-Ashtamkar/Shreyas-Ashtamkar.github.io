# Online start: the board opens for everyone together, once each has skipped or finished the setup screen. Nobody gone holds it up.
import os,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/')
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
def ok(c,label):
    print(('OK  ' if c else 'BAD ')+label); c or sys.exit(1)
errs=[]
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':412,'height':775},service_workers='block')
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    def mk(name,load=True):
        pg=ctx.new_page(); pg.on('pageerror',lambda e:errs.append(name+': '+str(e)))
        pg.add_init_script("window.CR_ZOOM=0;window.CR_PING_MS=700;window.CR_AWAY_MS=2500;window.CR_SETUP_MS=60000;if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('ad-console',JSON.stringify({name:%r,sound:false,load:%s}));}"%(name,'true' if load else 'false'))
        pg.goto(B); pg.click('#play'); return pg
    def online(pg):
        pg.click('#netbox .cover'); pg.wait_for_timeout(500); pg.click('#net'); pg.click('#well .cover'); pg.wait_for_timeout(450); pg.click('#well .go'); pg.wait_for_timeout(1200)
    def room(*names,**off):
        pgs=[mk(n,n not in off) for n in names]; host,guests=pgs[0],pgs[1:]; online(host); code=host.text_content('#code')
        for g in guests:
            online(g); g.click('#joinKey'); g.fill('#jcode',code); g.click('#jform button[type=submit]'); g.wait_for_selector('#myname')
        for g in guests: g.click('#rme')
        host.click('#rme'); host.wait_for_function("!document.querySelector('#wellR .start').classList.contains('locked')",timeout=8000)
        host.click('#wellR .cover'); host.wait_for_timeout(450); host.click('#wellR .go')
        for pg in pgs: pg.wait_for_function('AD.net.on')
        return pgs
    held=lambda pg:pg.is_visible('#setup')
    opens=lambda pgs:[pg.wait_for_function("!AD.net.holding&&document.querySelector('#setup').hidden&&!document.querySelector('#game').hidden",timeout=10000) for pg in pgs]
    said=lambda pg,t:pg.wait_for_function("t=>document.querySelector('#kp').textContent===t",arg=t,timeout=8000)

    A,Bo,Cy=room('Ann','Bob','Cy'); ok(all(held(x) and x.is_visible('#kskip') for x in (A,Bo,Cy)),'all three get the setup screen with Skip')
    Bo.screenshot(path='/tmp/ad-start-skip.png')
    A.click('#kskip'); said(A,'Waiting for Bob, Cy'); ok(held(A) and not A.is_visible('#kskip') and A.text_content('#kback')=='Leave','the host who skipped waits, and sees who for')
    A.keyboard.press('Escape'); ok(held(A) and A.evaluate('AD.net.on'),'Escape neither leaves nor skips the wait')
    Bo.click('#kskip'); said(Bo,'Waiting for Cy'); said(A,'Waiting for Cy'); ok(held(Bo),'a guest who skipped waits too'); Bo.screenshot(path='/tmp/ad-start-wait.png')
    Cy.close(); opens([A,Bo]); ok(True,'the one still loading leaves: the board opens for the rest')
    for x in (A,Bo): x.close()

    A,Bo,Cy=room('Ann','Bob','Cy')
    Cy.click('#kskip'); said(Cy,'Waiting for Ann, Bob'); Bo.click('#kskip'); said(Cy,'Waiting for Ann'); Cy.click('#kback'); ok(Cy.is_visible('#console') and not held(Cy),'Leave on the wait screen goes back to the console')
    A.click('#kskip'); opens([A,Bo]); ok(True,'the host skips last: everyone starts')
    for x in (A,Bo,Cy): x.close()

    A,Bo,Cy=room('Ann','Bob','Cy',Bob=1)
    A.click('#kskip'); said(A,'Waiting for Cy'); ok(held(Bo),'loading screen off counts as done, and still waits'); Cy.click('#kskip'); opens([A,Bo,Cy]); ok(True,'all three start together')
    st={x.evaluate('JSON.stringify(AD.S)') for x in (A,Bo,Cy)}; ok(len(st)==1,'same board')
    ok(not errs,'no page errors: %s'%errs); br.close()
