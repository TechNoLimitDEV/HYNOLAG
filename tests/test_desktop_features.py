import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch, Mock

import pyotp

import language
from account_ui import AccountDialog
from geography import Place, REFERENCE, COUNTRY, estimate, by_ping, ordered
from launcher import application, Launcher
import locate
from play import launch_prism
from profiles import Profiles
from routes import Series, COUNT
from tunnel import Exit, candidates


class Geography(unittest.TestCase):
    def test_two_legs(self):
        tokyo = Place('Tokyo','JP',35.68,139.76)
        nearest = ordered(tokyo, REFERENCE)[0]
        fastest = by_ping(tokyo, REFERENCE)[0]
        self.assertNotEqual(nearest.city, fastest.city)
        self.assertLess(estimate(tokyo, fastest).ms, estimate(tokyo, nearest).ms)
        london = Place('London','GB',54.3103,-1.9125)
        node = next(n for n in REFERENCE if n.city=='United Kingdom')
        path = estimate(london, node)
        self.assertEqual(path.first_km, 0)
        self.assertGreater(path.second_km, 6000)
        self.assertGreater(path.ms, 80)
        self.assertAlmostEqual(estimate(london, node, 106).ms, 106)

    def test_coverage(self):
        row="""<tr><td>United States</td><td>vpn123.opengw.net<br>1.2.3.4</td>
          <td>7 sessions</td><td>125.3 Mbps</td><td>SSTP Hostname :<br>
          <span>vpn123.opengw.net:1254</span></td></tr>"""
        nodes=candidates(row+row)
        self.assertEqual(len(nodes),1)
        self.assertEqual(nodes[0].nickname,'vpn123.opengw.net:1254')
        self.assertEqual(nodes[0].mbps,125.3)
        self.assertEqual(nodes[0].sessions,7)
        for bad in (row.replace(':1254', ':70000'),row.replace('net:1254','net.evil:443'),
                    row.replace('SSTP','OpenVPN'),row.replace('sessions','Academic Use Only'),
                    row.replace('net:1254','net:443&bad')):
            self.assertFalse(candidates(bad))
        self.assertGreaterEqual(len(set(COUNTRY.values())),100)

    def test_optional_location(self):
        data = dict(countryCode='GB', cityName='London', regionName='England', latitude=51.51234,
                    longitude=-0.1245, ipAddress='192.0.2.1')
        p = locate.parse(data)
        self.assertEqual(p.point, (51.51,-0.12))
        self.assertNotIn('192.0.2.1',repr(p))
        self.assertEqual(locate.parse(dict(data,cityName='')).kind,'region')
        for change in (dict(latitude=91),dict(longitude=float('nan')),dict(cityName='',regionName=''),
                       dict(countryCode='ZZZ'), dict(longitude=True)):
            with self.assertRaises(ValueError):
                locate.parse(dict(data,**change))
        with patch('locate.build_opener') as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.return_value=b' '*16385
            with self.assertRaises(ValueError):
                locate.lookup()
            request=opener.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, locate.URL)
            self.assertIsNone(request.data)

    @patch('play.subprocess.Popen')
    def test_launch(self, popen):
        with tempfile.TemporaryDirectory() as d:
            prism = Path(d).resolve()/'prismlauncher.exe'
            prism.touch()
            launch_prism(prism,'My instance')
            popen.assert_called_once_with([str(prism),'--launch','My instance','--server','mc.hypixel.net'],
                                           cwd=prism.parent, shell=False)
            for value in ('--help','../test','', 'bad|name'):
                with self.assertRaises(ValueError):
                    launch_prism(prism,value)
            with self.assertRaises(ValueError):
                launch_prism(Path(d)/'other.exe', 'test')


class Desktop(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        pref=patch.object(language,'FILE',Path(tmp.name)/'language.txt')
        pref.start()
        self.addCleanup(pref.stop)
        self.addCleanup(language.choose,language.current,False)
        language.choose('ru',False)
        self.app=application()
        self.win=Launcher()
        self.win.show()
        self.app.processEvents()
        self.addCleanup(self.win.close)

    def wait_for_job(self):
        deadline=time.monotonic()+3
        while self.win.job and time.monotonic()<deadline:
            self.app.processEvents()
            time.sleep(.005)
        self.assertIsNone(self.win.job)

    def test_where_and_servers(self):
        win=self.win
        self.assertEqual(win.next.text(),'Серверы')
        place=Place('London','CA',42.98,-81.24,'city','Ontario')
        with patch('locate.lookup',return_value=place) as get, patch.object(win,'ask',return_value=False):
            win.where.click()
            get.assert_not_called()
        with patch('locate.lookup',return_value=place), patch.object(win,'ask',return_value=True):
            win.where.click()
            self.wait_for_job()
        self.assertEqual(win.origin,place)
        self.assertEqual(win.query.text(),place.title)
        win.next.click()
        self.assertEqual(win.choices,by_ping(place, REFERENCE))
        self.assertFalse(win.connect.isEnabled())
        win.sort_button.click()
        self.assertEqual(win.choices,ordered(place, REFERENCE))
        win.language_button.click()
        self.assertEqual(win.origin,place)
        win.back.click()
        win.query.setText('Tokyo')
        win.next.click()
        self.assertEqual(win.origin.cc,'JP')
        win.back.click()
        with patch('locate.lookup',side_effect=TimeoutError), patch.object(win,'ask',return_value=True):
            win.where.click()
            self.wait_for_job()
        self.assertEqual(win.query.text(),'Tokyo')
        self.assertTrue(win.query.isEnabled())

    def test_profile_ui(self):
        store=Profiles()
        w=self.win
        d=AccountDialog(w,store)
        self.assertTrue(d.create)
        d.email.setText('example@example.org')
        d.nick.setText('Demo')
        d.password.setText('demo password!')
        d.submit.click()
        w.session=d.session
        w.query.setText('Toronto')
        relays=[Exit('Canada','vpn123.opengw.net')]
        with patch('worker.directory',return_value=relays):
            w.next.click()
            self.wait_for_job()
        self.assertTrue(w.connect.isEnabled())
        settings=AccountDialog(w,store,w.session)
        settings.configure()
        settings.password.setText('demo password!')
        settings.code.setText(pyotp.TOTP(settings.secret).now())
        settings.submit.click()
        self.assertTrue(settings.session.enabled)
        self.assertIsNone(settings.secret)
        login=AccountDialog(w,store)
        self.assertFalse(login.create)
        login.email.setText('example@example.org')
        login.password.setText('demo password!')
        login.submit.click()
        self.assertIsNone(login.session)
        self.assertEqual(w.session.place.name,'Toronto')

    def test_one_click(self):
        win=self.win
        win.next.click()
        win.nodes=[Exit('Canada','vpn123.opengw.net')]
        win.live=True
        win.relist()
        old=dict(pong=140,source='a')
        new=dict(pong=110,source='b')
        with patch.object(win.tunnel,'_run') as command, patch.object(win,'ask') as ask, \
                patch('network.destinations', return_value=['1.1.1.1']), \
                patch('network.probe', side_effect=[old,new]):
            win.connect.click()
            self.wait_for_job()
            ask.assert_not_called()
            self.assertEqual(win.connected,win.nodes[0])
            self.assertEqual(win.connect.text(),'Disconnect')
            self.assertIn('110',win.metrics[3].text())
            win.connect.click()
            self.wait_for_job()
            self.assertIsNone(win.connected)
            self.assertEqual([x.args[0] for x in command.call_args_list],['setup','dial','check','remove'])

    def test_measured_candidate(self):
        w=self.win
        w.next.click()
        picked=w.choices[2]
        def series(ms,src,node=None):
            return Series(str(node),[dict(pong=ms,source=src)]*COUNT,node)
        w.job=Mock(task='compare', rows=[series(150,'a'), series(120,'b',picked), series(152,'a')])
        with patch('launcher.QMessageBox.information'):
            w.finish((True,'done'))
        self.assertEqual(w.best,picked)
        self.assertEqual(w.choices[w.servers.currentRow()],picked)
        self.assertIn('120',w.caption.text())
        w.language_button.click()
        self.assertEqual(w.measured[picked],120)
        w.back.click()
        self.assertFalse(w.measured)
