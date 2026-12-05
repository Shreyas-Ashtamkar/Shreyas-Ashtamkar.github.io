"""Online stress: N players, injected latency, frantic clicking. Checks hashes, animation counts, resync/state traffic."""
import os,sys,json,random
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
N=int(sys.argv[1]) if len(sys.argv)>1 else 3
LAT=int(sys.argv[2]) if len(sys.argv)>2 else 90
MOVES=int(sys.argv[3]) if len(sys.argv)>3 else 60
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mockpeer.js')).read()
FLYCOUNT="window.__fly=0;new MutationObserver(ms=>ms.forEach(m=>m.addedNodes.forEach(n=>{if(n.classList&&n.classList.contains('fly'))window.__fly++;}))).observe(document,{subtree:true,childList:true});"
def mk(ctx,name):
    pg=ctx.new_page();pg.errs=[]
    pg.on('pageerror',lambda e,pg=pg:pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cr-settings',JSON.stringify({sound:false,speed:0.6,haptics:false,name:%s,menu:'classic'}));window.CR_AWAY_MS=4000;window.__lat=%d;"%(json.dumps(name),LAT))
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>{"+FLYCOUNT+"});")
    pg.goto(B,wait_until='load');return pg
def click(pg,sel):pg.click(sel)
with sync_playwright() as p:
    br=p.chromium.launch();ctx=br.new_context(viewport={'width':420,'height':800})
    ctx.route('**/peerjs*',lambda r:r.fulfill(body=MOCK,content_type='application/javascript'))
    pgs=[mk(ctx,'P%d'%i) for i in range(N)];A=pgs[0]
    A.click('#sMode button[data-v="friends"]');A.click('#sWhere button[data-v="online"]');A.click('#sRole button[data-v="host"]')
    A.click('#sF button[data-v="%d"]'%(N-1));A.click('#sS button[data-v="s"]');A.click('#bStart');A.wait_for_selector('#lbCode b')
    code=A.inner_text('#lbCode b')
    for g in pgs[1:]:
        g.click('#sMode button[data-v="friends"]');g.click('#sWhere button[data-v="online"]');g.click('#sRole button[data-v="join"]');g.fill('#code',code);g.click('#bJoin');g.wait_for_timeout(500)
    A.wait_for_timeout(600)
    for pg in pgs: pg.click('#bReady')
    A.wait_for_function("CR.net.on",timeout=8000); A.wait_for_timeout(1500)
    print('started',[pg.evaluate("[CR.net.me,CR.net.on,CR.S.moves]") for pg in pgs])
    random.seed(7);played=0
    for step in range(MOVES*6):
        if A.evaluate("CR.S.over") or played>=MOVES:break
        for pg in pgs:
            try:
                st=pg.evaluate("[CR.S.cur===CR.net.me&&!CR.S.over, [...Array(CR.S.R*CR.S.C).keys()].filter(i=>CR.Engine.legal(CR.S,i))]")
            except Exception as e: continue
            if st[0] and st[1]:
                pg.locator('.cell').nth(random.choice(st[1])).click();played+=1;pg.wait_for_timeout(random.randint(5,60))
        A.wait_for_timeout(random.randint(20,120))
    for _ in range(60):  # let every client finish animating and catch up
        A.wait_for_timeout(250)
        st=[pg.evaluate("[CR.S.moves,CR.busy]") for pg in pgs]
        if len({x[0] for x in st})==1 and not any(x[1] for x in st): break
    A.wait_for_timeout(1500)
    hs=[pg.evaluate("CR.Engine.hash(CR.S)") for pg in pgs]
    sig=[pg.evaluate("[CR.S.moves,CR.S.cur,Array.from(CR.S.cnt).join('')]") for pg in pgs]
    print('moves',[s[0] for s in sig],'cur',[s[1] for s in sig])
    print('HASH SAME',len(set(hs))==1,hs)
    print('fly counts',[pg.evaluate("window.__fly") for pg in pgs])
    print('traffic',[pg.evaluate("window.__cnt||{}") for pg in pgs])
    print('errors',[pg.errs for pg in pgs])
    fl=[pg.evaluate("window.__fly") for pg in pgs]
    problems=[]
    if len(set(hs))!=1: problems.append('hashes differ')
    if len(set(fl))!=1: problems.append('animation counts differ')
    if any(pg.errs for pg in pgs): problems.append('page errors')
    br.close()
    if problems:
        print('STRESS FAILED:',problems);sys.exit(1)
    print('stress ok')
