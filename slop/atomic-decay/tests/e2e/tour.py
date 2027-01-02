# The tours: the welcome on a first visit, one more the first time each thing is found, and the console put back afterwards.
import os,sys
from playwright.sync_api import sync_playwright
B=os.environ.get('AD_URL','http://localhost:8766/'); bad=[]
def ok(c,label):
    print(('OK  ' if c else 'BAD ')+label); c or bad.append(label)
with sync_playwright() as p:
    br=p.chromium.launch(); ctx=br.new_context(viewport={'width':360,'height':640}); ctx.route('**/peerjs*',lambda r:r.abort())
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.set_default_timeout(6000)
    pg.add_init_script("window.CR_NEWS=1;window.said=[];if(window.speechSynthesis){speechSynthesis.speak=u=>said.push(u.text);}"); pg.goto(B)
    up=lambda: pg.is_visible('#tour'); step=lambda: pg.inner_text('#tstep')
    def walk(name):
        n=pg.evaluate('k=>AD_TOUR.tours[k].length',name); shown=0
        for k in range(n):
            pg.wait_for_timeout(250); shown+=pg.inner_text('#tsay')==pg.evaluate('([a,k])=>AD_TOUR.tours[a][k].say',[name,k]); pg.click('#tnext')
        ok(shown==n and not up(),name+': every step shows its caption, then it ends')
    pg.wait_for_selector('#tour:not([hidden])'); pg.wait_for_timeout(6000); ok(step().startswith('1 of'),'the welcome waits for Start'); pg.click('#tnext'); pg.click('#tpause'); at=step(); pg.wait_for_timeout(9000); ok(step()==at,'Pause holds the step'); pg.click('#tpause')
    pg.wait_for_function("document.querySelector('#tstep').textContent.startsWith('3 of')",timeout=12000); ok(True,'it moves on by itself')
    pg.evaluate('AD_TOUR.end()'); pg.evaluate("AD_TOUR.start('welcome')")
    ok(pg.is_disabled('#tback'),'Back is off on the first step'); pg.click('#tnext'); pg.click('#tnext'); pg.click('#tback'); ok(step().startswith('2 of') and pg.inner_text('#tsay')==pg.evaluate("AD_TOUR.tours.welcome[1].say"),'Back replays the step before'); pg.evaluate('AD_TOUR.end()'); pg.evaluate("AD_TOUR.start('welcome')"); walk('welcome')
    for clip in('wipe',): ok(pg.evaluate("n=>{const c=AD_TOUR.clips[n]().at(-1).c;return c.some(x=>x.n&&x.o===1)&&!c.some(x=>x.n&&x.o===0)}",clip),clip+': the player shown really loses everything')
    for n,lo,hi in(('welcome',30,40),('critical',10,15),('meltdown',10,15),('online',10,15)):
        secs=pg.evaluate('n=>AD_TOUR.seconds(n)',n); ok(lo<=secs<=hi,'%s runs %.1f s (wanted %d to %d)'%(n,secs,lo,hi))
    pg.reload(); pg.wait_for_timeout(600); ok(not up() and not pg.is_visible('#news'),'the welcome shows only once')
    pg.click('#play'); pg.click('.mark[data-lvl=mid]'); pg.wait_for_selector('#tour:not([hidden])'); walk('critical')
    ok(pg.is_visible('#knob') and pg.get_attribute('#window','data-tier')=='mid','back on the console, still on Critical')
    pg.click('.mark[data-lvl=novice]'); pg.click('.mark[data-lvl=mid]'); pg.wait_for_timeout(1500); ok(not up(),'Critical shows only once')
    pg.click('.mark[data-lvl=expert]'); pg.wait_for_selector('#tour:not([hidden])'); walk('meltdown')
    pg.click('#netbox .cover'); pg.wait_for_timeout(500); pg.click('#net'); pg.wait_for_selector('#tour:not([hidden])'); walk('online')
    ok(pg.get_attribute('#net','aria-checked')=='true','the switch stays on')
    ok(not errs,'no page errors '+str(errs[:2])); br.close()
print(len(bad),'failed'); sys.exit(1 if bad else 0)
