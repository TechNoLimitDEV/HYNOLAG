"""Reproducible screenshots with no network traffic or account state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from launcher import application, Launcher
import language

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
    assert win.next.text().startswith(language.tr('Select region','Выбрать регион'))

    def capture(name):
        app.processEvents()
        suffix='-ru' if code=='ru' else ''
        assert win.grab().save('docs/'+name+suffix+'.png')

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
