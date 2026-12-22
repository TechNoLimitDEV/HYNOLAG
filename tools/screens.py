"""Reproducible screenshots with no network traffic or account state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from launcher import application, Launcher
import language
from tempfile import TemporaryDirectory
from account_ui import AccountDialog
from profiles import Profiles

app=application()

for code in ('en','ru'):
    language.choose(code,save=False)
    win=Launcher()
    win.resize(1190,768)
    win.show()
    metrics=win.next.fontMetrics()
    # Compare real advances to catch a fallback that draws identical boxes.
    print('Screenshot font',win.next.font().toString(),app.platformName(),
          [metrics.horizontalAdvance(c) for c in 'WiШг'],
          [metrics.inFontUcs4(ord(c)) for c in 'WiШг'])
    for narrow,wide in [('iiii','WWWW'),('гггг','ШШШШ')]:
        assert metrics.horizontalAdvance(wide)>metrics.horizontalAdvance(narrow), 'Missing glyphs'
    assert win.next.text().startswith(language.tr('Servers','Серверы'))

    def capture(name):
        app.processEvents()
        suffix='-ru' if code=='ru' else ''
        assert win.grab().save('docs/'+name+suffix+'.png')

    with TemporaryDirectory() as tmp:
        dialog=AccountDialog(win,Profiles(Path(tmp)/'profiles.db'))
        dialog.show()
        app.processEvents()
        suffix='-ru' if code=='ru' else ''
        assert dialog.grab().save('docs/signup'+suffix+'.png')
        dialog.close()
    capture('region')
    win.query.setText('Toronto')
    win.timer.stop()
    win.search_changed()
    capture('search')
    win.query.clear()
    win.advance()
    capture('route')
    win.place_page()
    win.query.setText('Tokyo')
    win.advance()
    capture('pacific')
    win.close()

# A non-dialling integration check on the hosted Windows builder. No traffic is
# sent to the game or the volunteer hosts. Never alter a developer's VPN profiles.
import os
if (sys.platform=='win32' and os.environ.get('GITHUB_ACTIONS')=='true'
        and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'):
    import tunnel
    import secrets
    try:
        relays=tunnel.directory()
        print('Live SSTP directory:',len(relays),'relays in',len(set(n.city for n in relays)),'countries')
    except tunnel.Unavailable as exc:
        print('Directory diagnostic:',exc)
    client=tunnel.Client()
    client.name='HYNOLAG-CI-'+secrets.token_hex(8)
    client.node=tunnel.Exit('Test','test.invalid:4455')
    client.addresses=('192.0.2.1',)
    try:
        client._run('setup')
        print('SSTP split profile and test /32 created without dialling')
    finally:
        client.restore()
        print('Temporary test profile removed')
