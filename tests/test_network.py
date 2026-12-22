import socket
import threading
import time
import unittest
from unittest.mock import patch, Mock

import network as net


class Wire(unittest.TestCase):
    def exchange(self, bad=False):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            listener.listen(1)
            listener.settimeout(3)
            received = []

            def serve():
                s, _ = listener.accept()
                with s:
                    end = time.monotonic() + 2
                    received.append(net.receive(s, end, 100))
                    received.append(net.receive(s, end, 10))
                    status = net.frame(b'\x00' + net.frame(b'{"description":"test"}'))
                    s.sendall(status[:2])
                    s.sendall(status[2:])
                    ping = net.receive(s, end, 9)
                    received.append(ping)
                    s.sendall(net.frame(ping if not bad else b'\x01broken!!'))

            worker = threading.Thread(target=serve)
            worker.start()
            result = net.probe('127.0.0.1', listener.getsockname()[1])
            worker.join()
            self.assertEqual(received[:2], [b'\x00\x2f\x0emc.hypixel.net\x63\xdd\x01', b'\x00'])
            self.assertEqual(len(received[2]), 9)
            return result

    def test_roundtrip(self):
        result = self.exchange()
        self.assertIsNone(result['error'])
        self.assertGreaterEqual(result['pong'], 0)

    def test_bad_pong(self):
        self.assertEqual(self.exchange(True)['error'], 'pong')

    def test_limits(self):
        self.assertEqual(net.varint(128), b'\x80\x01')
        for input_bytes in [b'\0', net.varint(1001), b'\xff'*5]:
            sock = Mock()
            sock.recv.side_effect = [bytes([n]) for n in input_bytes]
            with self.assertRaises(ValueError):
                net.receive(sock, time.monotonic()+1, 1000)

    def test_no_private_address(self):
        with patch.object(socket,'getaddrinfo',return_value=[(0,0,0,0,('127.0.0.1',0))]):
            with self.assertRaises(OSError):
                net.resolve()


