import os,tempfile
from playwright.sync_api import sync_playwright
B=os.environ.get('CR_URL','http://localhost:8766/')
with sync_playwright() as p:
    br=p.chromium.launch()
    ctx=br.new_context(viewport={'width':420,'height':800})
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: errs.append('console:'+m.text) if m.type=='error' else None)
    pg.route('**/peerjs*',lambda r:r.abort())
    pg.add_init_script("if(!localStorage.getItem('cr-settings'))localStorage.setItem('cr-settings',JSON.stringify({menu:'classic'}))")  # this file covers the classic menu; atom.py covers the default one
    pg.goto(B,wait_until='load'); pg.wait_for_timeout(300)
    # menu defaults
    print('menu visible',pg.locator('#menu').is_visible(),'level row',pg.locator('#rowLvl').is_visible())
    pg.screenshot(path=os.path.join(tempfile.gettempdir(),'v2-menu.png'))
    vis=lambda i:pg.locator(i).is_visible()
    print('PROG start: only mode visible ->',[vis(i) for i in ['#sMode','#rowLvl','#rowWhere','#rowN','#bStart']])
    pg.click('#sMode button[data-v="ai"]'); print('PROG ai: level shown, players/play hidden ->',[vis(i) for i in ['#rowLvl','#rowN','#bStart']])
    pg.click('#sL button[data-v=hard]'); print('PROG after level: players+play shown ->',[vis(i) for i in ['#rowN','#rowGrid','#bStart']])
    pg.click('#sMode button[data-v="friends"]'); print('PROG friends: how shown, level hidden ->',[vis(i) for i in ['#rowWhere','#rowLvl','#rowRole']])
    pg.click('#sWhere button[data-v="online"]'); print('PROG online: host/join shown, play hidden ->',[vis(i) for i in ['#rowRole','#bStart']])
    pg.click('#sRole button[data-v="host"]'); pg.click('#sA button[data-v="2"]'); print('PROG host: friends, AI, code, level2 ->',[vis(i) for i in ['#rowFr','#rowAi','#rowCode','#rowLvl2','#rowName']],'fr',pg.evaluate("CR.cfg.fr"),'ai',pg.evaluate("CR.cfg.ai"))
    pg.click('#sA button[data-v="0"]'); pg.click('#sF button[data-v="3"]'); print('ai clamped to',pg.evaluate("CR.cfg.ai"),'friends',pg.evaluate("CR.cfg.fr"),'| code placeholder',pg.get_attribute('#ccode','placeholder'))
    pg.click('#sRole button[data-v="join"]'); print('PROG join: code row ->',[vis(i) for i in ['#rowJoin','#rowN','#rowAi','#rowFr']])
    pg.click('#sS button[data-v=x]') if False else None
    pg.click('#sMode button[data-v="ai"]'); pg.click('#sS button[data-v=x]')
    pg.click('#custom button[data-k=cols][data-d="1"]'); pg.click('#custom button[data-k=rows][data-d="-1"]')
    print('custom',pg.inner_text('#vC'),pg.inner_text('#vR'))
    pg.click('#sMode button[data-v="ai"]'); pg.click('#sL button[data-v="medium"]'); pg.click('#bStart'); pg.wait_for_timeout(300)
    print('cells',pg.locator('.cell').count(),'expected',7*8)
    # human move, then CPU should answer
    pg.locator('.cell').nth(0).click(); pg.wait_for_timeout(2500)
    owners=pg.evaluate("[...CR.S.own].filter(o=>o>=0).length")
    print('occupied after human+cpu',owners,'turn',pg.evaluate("CR.S.cur"),'moves',pg.evaluate("CR.S.moves"))
    # undo returns to empty board
    pg.click('#bUndo'); pg.wait_for_timeout(200)
    print('after undo moves',pg.evaluate("CR.S.moves"),'occupied',pg.evaluate("[...CR.S.own].filter(o=>o>=0).length"))
    # keyboard play
    pg.locator('.cell').nth(0).focus(); pg.keyboard.press('ArrowRight'); pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
    print('kbd move own[1]=',pg.evaluate("CR.S.own[1]"))
    # hint
    pg.wait_for_timeout(2000); pg.click('#bHint'); pg.wait_for_timeout(900)
    print('hint cell',pg.locator('.cell.hint').count())
    # settings persist
    pg.click('#bSet'); pg.click('#tShapes'); pg.click('#sLook button[data-v=light]'); pg.click('#sSpeed button[data-v="0.6"]')
    pg.screenshot(path=os.path.join(tempfile.gettempdir(),'v2-settings.png')); pg.click('#bSetDone')
    pg.reload(wait_until='load'); pg.wait_for_timeout(300)
    print('persisted look',pg.evaluate("document.documentElement.dataset.look"),'shapes',pg.evaluate("document.documentElement.classList.contains('shapes')"),'speed',pg.evaluate("CR.settings.speed"))
    pg.click('#sMode button[data-v="friends"]'); pg.click('#sWhere button[data-v="local"]'); pg.click('#sN button[data-v="3"]'); pg.click('#bStart'); pg.wait_for_timeout(200)
    for i in [0,1,2]: pg.locator('.cell').nth(i*7).click(); pg.wait_for_timeout(120)
    pg.screenshot(path=os.path.join(tempfile.gettempdir(),'v2-game-light.png'))
    pg.click('#bSet'); pg.click('#bLog'); print('log items',pg.locator('#logList li').count()); pg.keyboard.press('Escape')
    print('errors',errs)
    br.close()
