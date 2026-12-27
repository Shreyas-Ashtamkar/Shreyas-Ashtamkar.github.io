"""Get around the reactor menu from any test."""
def _scene(pg,name):
    if pg.evaluate("CR.Menu.scene")!=name: pg.evaluate("n=>CR.Menu.show(n)",name); pg.wait_for_timeout(1800)  # the camera glides
def host(pg,code=None):
    _scene(pg,'online'); pg.click('#vHost')
    if code:  # a custom room code is typed in the lobby
        pg.wait_for_function("CR.net.isHost&&!CR.net.boot&&!!CR.net.peer",timeout=6000)
        pg.click('#lbCodeV'); pg.keyboard.press('Control+A'); pg.keyboard.type(code); pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
def join(pg,code):
    _scene(pg,'online'); pg.fill('#code',code); pg.click('#bJoin')
def pass_n_play(pg):
    _scene(pg,'multi'); pg.click('#vPass'); pg.wait_for_selector('#lobby',state='visible')
