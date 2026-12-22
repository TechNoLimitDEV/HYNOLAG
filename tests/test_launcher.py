import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest
import sys
from unittest.mock import patch
from pathlib import Path
from xml.etree import ElementTree
from geography import ASSETS, Index, REFERENCE, ordered, km
from launcher import application, Launcher
from windscribe import candidates


class Geography(unittest.TestCase):
    def test_atlas(self):
        index=Index()
        self.assertGreater(len(index.items),5000)
        self.assertEqual(index.search('Москва')[0].name,'Moscow')
        self.assertEqual(index.search('-77.83,166.6')[0].kind,'point')
        self.assertEqual(index.search('91.1,181.6'),[])
        self.assertEqual(ordered(index.search('Tokyo')[0],REFERENCE)[0].city,'Seattle')
        self.assertEqual(ordered(index.search('Toronto')[0],REFERENCE)[0].city,'Toronto')
        self.assertLess(km((0,179.5),(0,-179.5)),112)
        if index.db:
            self.assertTrue(index.search('Novosibirsk'))
            self.assertTrue(index.search('Омск'))

    def test_locations(self):
        self.assertEqual(len(candidates('Canada West - Calgary - Test\nCanada East - Montreal - Test 2\nUS East - Boston - Test 3 (Pro)')),2)

    def test_setup(self):
        root=ElementTree.parse('installer/Setup.xaml')
        names={e.get('Name') for e in root.iter()}
        self.assertTrue({'Install','Browse','Drives','Shortcut','Progress','Target','Logo','Info'}<=names)

    def test_window(self):
        app=application()
        errors=[]
        hook=patch.object(sys,'excepthook',lambda typ,err,tb:errors.append(str(err)))
        hook.start()
        self.addCleanup(hook.stop)
        win=Launcher()
        win.show()
        app.processEvents()
        self.assertFalse(win.grab().isNull())
        win.query.setText('Toronto')
        win.advance()
        self.assertEqual(win.metrics[0].text(),'Toronto')
        self.assertFalse(win.connect.isEnabled())
        win.place_page()
        win.query.setText('Nonexistent-test-city-338863')
        win.advance()
        self.assertFalse(win.next.isEnabled())
        win.query.setText('Москва')
        win.advance()
        win.nodes=win.nodes[:1]
        win.relist()
        self.assertEqual(win.servers.count(),1)
        win.close()
        app.processEvents()
        self.assertEqual(errors,[])
