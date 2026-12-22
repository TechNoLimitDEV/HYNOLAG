from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from launcher import application, Launcher
app=application()
win=Launcher()
win.resize(1190,768)
win.show()
for stage in ('region','route'):
    app.processEvents()
    assert win.grab().save('docs/'+stage+'.png')
    win.advance()
