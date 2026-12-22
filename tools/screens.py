"""Reproducible screenshots with no network traffic or account state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from launcher import application, Launcher, QMessageBox, QTimer
from routes import Series, compare

app=application()
win=Launcher()
win.resize(1190,768)
win.show()

def capture(name):
    app.processEvents()
    assert win.grab().save('docs/'+name+'.png')

capture('region')
win.query.setText('Toronto')
win.timer.stop()
win.search_changed()
capture('search')
win.query.clear()
win.advance()
capture('route')
win.query.clear()
win.place_page()
win.query.setText('Tokyo')
win.advance()
win.servers.setCurrentRow(0)
capture('pacific')
win.close()
