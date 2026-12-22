import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
import language
from launcher import application, Launcher
import routes


class Languages(TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(language.choose,language.current,False)
        replacement=patch.object(language,'FILE',Path(folder.name)/'HYNOLAG'/'language.txt')
        replacement.start()
        self.addCleanup(replacement.stop)
        language.choose(language.read(),False)

    def test_preference(self):
        self.assertEqual(language.current,'en')
        self.assertTrue(language.choose('ru'))
        self.assertEqual(language.read(),'ru')
        language.FILE.write_bytes(b'unknown')
        self.assertEqual(language.read(),'en')

    def test_switch_route(self):
        app=application()
        w=Launcher()
        w.show()
        self.assertIn('Select region',w.next.text())
        w.query.setText('Москва')
        w.advance()
        w.servers.setCurrentRow(3)
        w.language_button.click()
        app.processEvents()
        self.assertEqual(w.title.text(),'Москва')
        self.assertEqual(w.servers.currentRow(),3)
        self.assertEqual(w.direct.text(),'Замер сети')
        self.assertEqual(language.read(),'ru')
        w.language_button.click()
        self.assertEqual(w.title.text(),'Moscow')
        self.assertEqual(w.direct.text(),'Test network')
        w.close()

    def test_cmd(self):
        for option,word in [('','Measure only'),('2','Только замер'),('','Только замер'),('1','Measure only')]:
            out=StringIO()
            with patch('builtins.input',side_effect=[option,'0']),redirect_stdout(out):
                routes.main()
            self.assertIn(word,out.getvalue())
