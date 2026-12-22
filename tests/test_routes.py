import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch, Mock

from tunnel import Client, Exit, Unavailable, RestoreError, shortlist
from worker import Job
import routes

NODE=Exit('United States','vpn123.opengw.net:1254')
LISTING=[NODE, Exit('Canada','vpn124.opengw.net'), Exit('Canada','vpn125.opengw.net')]
IPS=['1.1.1.1']


def series(name, value, address='a'):
    return routes.Series(name, [dict(tcp=20, pong=value, source=address, error=None)
                                for i in range(routes.COUNT)])


class Tests(unittest.TestCase):
    def test_nodes(self):
        self.assertEqual(shortlist(LISTING), LISTING[:2])

    def test_compare(self):
        a,b,c = series('direct',150),series('test',138,'b'),series('direct',148)
        self.assertIs(routes.compare([a,b,c])[0],b)
        self.assertIsNone(routes.compare([a,series('same adapter',120),c])[0])
        self.assertIsNone(routes.compare([a,series('noise',147,'b'),c])[0])
        self.assertIsNone(routes.compare([a,b,series('different',170)])[0])
        b.samples[0]['pong']=None
        self.assertIsNone(routes.compare([a,b,c])[0])

    def test_spikes(self):
        a,b=series('direct',150),series('test',123,'b')
        b.samples[0]['pong']=b.samples[1]['pong']=270
        self.assertIsNone(routes.compare([a,b,a])[0])

    def test_single_peak(self):
        a,b=series('direct',150),series('test',123,'b')
        b.samples[0]['pong']=300
        self.assertIsNone(routes.compare([a,b,a])[0])

    def test_privacy(self):
        with tempfile.TemporaryDirectory(dir='.') as folder:
            p=routes.save([series('direct',125,'10.0.0.1')],Path(folder))
            data=p.read_text(encoding='utf-8-sig')
            self.assertNotIn('10.0.0.1',data)
            self.assertEqual(len(data.splitlines()),routes.COUNT+1)

    def test_already_on(self):
        client=Client()
        client._run=Mock()
        client.connect(NODE,IPS)
        with self.assertRaises(Unavailable):
            client.connect(LISTING[1],IPS)
        self.assertEqual(client.node,NODE)
        self.assertEqual(client._run.call_count,2)

    def test_bad_endpoint(self):
        client=Client()
        client._run=Mock()
        for host in ('evil.test','vpn.opengw.net:0','bad&whoami.opengw.net','vpn.opengw.net;bad',''):
            with self.assertRaises(Unavailable):
                client.connect(Exit('Canada',host),IPS)
        with self.assertRaises(Unavailable):
            client.connect(NODE,['127.0.0.1'])
        client._run.assert_not_called()

    def test_interrupted(self):
        client=Client()
        client._run=Mock()
        with self.assertRaises(KeyboardInterrupt):
            with client.temporary(NODE,IPS):
                raise KeyboardInterrupt
        self.assertIsNone(client.node)
        self.assertEqual(client._run.call_args.args,('remove',))

    def test_disconnect_failed(self):
        client=Client()
        client._run=Mock(side_effect=[None,None,Unavailable()])
        client.connect(NODE,IPS)
        with self.assertRaises(RestoreError):
            client.restore()
        self.assertEqual(client.node,NODE)

    def test_connection_failed(self):
        client=Client()
        client._run=Mock(side_effect=[None,Unavailable(),None])
        with self.assertRaises(Unavailable):
            client.connect(NODE,IPS)
        self.assertIsNone(client.node)
        self.assertEqual(client._run.call_args.args,('remove',))

    def test_unverified_pong(self):
        job=Job('connect',[NODE])
        job.client._run=Mock()
        with patch('network.destinations',return_value=IPS),patch('network.probe',return_value=dict(pong=130,source='a')):
            with self.assertRaises(Unavailable):
                job.perform()
        self.assertIsNone(job.client.node)
        self.assertEqual(job.client._run.call_args.args,('remove',))

    def test_declined(self):
        client=Mock()
        with patch('routes.directory',return_value=LISTING),patch('builtins.input',side_effect=['','']), redirect_stdout(StringIO()):
            routes.automatic(client)
        client.temporary.assert_not_called()

    def test_flow(self):
        client=Client()
        client._run=Mock()
        def probe(ip):
            return dict(tcp=10,pong=135 if client.node else 151,source='b' if client.node else 'a',error=None)
        output=StringIO()
        with patch('routes.directory',return_value=LISTING),patch('builtins.input',side_effect=['1','1','']),patch('time.sleep'), \
             patch('network.destinations',return_value=IPS), patch('network.probe',side_effect=probe), \
             patch('routes.save'),redirect_stdout(output):
            routes.automatic(client)
        self.assertIsNone(client.node)
        self.assertIn('16.0',output.getvalue())
