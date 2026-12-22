import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch, Mock

from windscribe import Client, Exit, Unavailable, RestoreError, candidates, shortlist
import routes

LISTING = """US East - Chicago - Cub (Pro)
US East - New York - Empire (10 Gbps)
Canada East - Toronto - The 6
Canada East - Toronto - Comfort Zone
US East - Boston - MIT (Disabled)
US East - Miami - Snow (Pro) (10 Gbps)
US East - New York - -n
US East - New York - Abc & echo
US East - Dallas - 123 (Unknown)
Germany - Frankfurt - Castle
"""
OFF = 'Login:      Logged in\nConnection:  Disconnected\n'
ON = 'Login: Logged in\nConnection: Connected to New York\nIP: 192.0.2.1 (VPN)\n'
NODE = Exit('New York', 'Empire')


def series(name, value, address='a'):
    return routes.Series(name, [dict(tcp=20, pong=value, source=address, error=None)
                                for i in range(routes.COUNT)])


class Tests(unittest.TestCase):
    def test_nodes(self):
        items = candidates(LISTING)
        self.assertEqual(len(items), 3)
        self.assertEqual(shortlist(items), [NODE, Exit('Toronto', 'The 6')])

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
        client=Client.__new__(Client)
        client.call=Mock(return_value=ON)
        with self.assertRaises(Unavailable):
            with client.temporary(NODE):
                self.fail('unexpected VPN change')
        client.call.assert_called_once_with('status')

    @patch('time.sleep',return_value=None)
    def test_interrupted(self,_):
        client=Client.__new__(Client)
        client.call=Mock(side_effect=[OFF,'',ON,'',OFF])
        with self.assertRaises(KeyboardInterrupt):
            with client.temporary(NODE):
                raise KeyboardInterrupt
        self.assertEqual([x.args[0] for x in client.call.call_args_list],
                         ['status','connect','status','disconnect','status'])

    @patch('time.sleep',return_value=None)
    def test_disconnect_failed(self,_):
        client=Client.__new__(Client)
        client.call=Mock(return_value=ON)
        with self.assertRaises(RestoreError):
            client.restore()

    @patch('time.sleep',return_value=None)
    def test_connection_failed(self,_):
        client=Client.__new__(Client)
        client.call=Mock(side_effect=[OFF,Unavailable('timeout'),'',OFF])
        with self.assertRaises(Unavailable):
            with client.temporary(NODE):
                self.fail()
        self.assertEqual(client.call.call_args_list[-2].args,('disconnect',))

    def test_declined(self):
        client=Mock()
        client.call.return_value=LISTING
        with patch('builtins.input',side_effect=['','']), redirect_stdout(StringIO()):
            routes.automatic(client)
        client.temporary.assert_not_called()

    def test_flow(self):
        client=Client.__new__(Client)
        state=[False]
        def call(cmd,*args):
            if cmd=='status':
                return ON if state[0] else OFF
            if cmd=='locations':
                return LISTING
            if cmd=='connect':
                self.assertEqual(args,('Empire',))
                state[0]=True
            if cmd=='disconnect':
                state[0]=False
        def probe(ip):
            return dict(tcp=10,pong=135 if state[0] else 151,source='b' if state[0] else 'a',error=None)
        client.call=call
        output=StringIO()
        with patch('builtins.input',side_effect=['1','1','']),patch('time.sleep'), \
             patch('network.resolve',return_value='192.0.2.1'), patch('network.probe',side_effect=probe), \
             patch('routes.save'),redirect_stdout(output):
            routes.automatic(client)
        self.assertFalse(state[0])
        self.assertIn('от 16.0 мс',output.getvalue())
