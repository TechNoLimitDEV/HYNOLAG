"""One Java Edition status exchange. No login, game traffic or ICMP to Hypixel."""
import ipaddress
import secrets
import socket
import struct
import time

HOST, PORT = 'mc.hypixel.net', 25565


def destinations():
    found = []
    for item in socket.getaddrinfo(HOST, PORT, socket.AF_INET, socket.SOCK_STREAM):
        address = item[4][0]
        if ipaddress.ip_address(address).is_global and address not in found:
            found.append(address)
    if not found or len(found)>32:
        raise OSError("no usable public IPv4 set")
    return found


def resolve():
    return destinations()[0]


def varint(n):
    if not 0 <= n < 2**31:
        raise ValueError('bad length')
    out = bytearray()
    while n > 127:
        out.append(128 | (n & 127))
        n >>= 7
    out.append(n)
    return bytes(out)


def frame(body):
    return varint(len(body)) + body


def read_exact(sock, n, deadline):
    data = bytearray()
    while len(data) < n:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        sock.settimeout(left)
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise EOFError
        data.extend(chunk)
    return bytes(data)


def receive(sock, deadline, limit):
    length = 0
    for shift in range(0, 35, 7):
        byte = read_exact(sock, 1, deadline)[0]
        length |= (byte & 127) << shift
        if not byte & 128:
            if not 0 < length <= limit:
                raise ValueError('invalid packet size')
            return read_exact(sock, length, deadline)
    raise ValueError('invalid VarInt')


def probe(address, port=PORT):
    """Pin one resolved address so both phases use the same endpoint."""
    tcp = source = None
    stage = 'tcp'
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(3.8)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            start = time.monotonic()
            deadline = start + 3.8
            s.connect((address, port))
            tcp = round(1000 * (time.monotonic() - start), 1)
            source = s.getsockname()[0]
            # Status state, Java protocol 47. Wait for status before timing Pong.
            hello = b'\x00' + varint(47) + frame(HOST.encode()) + struct.pack('>HB', PORT, 1)
            stage = 'status'
            s.sendall(frame(hello) + frame(b'\x00'))
            status = receive(s, deadline, 256 * 1024)
            if len(status) < 3 or status[0] != 0:
                raise ValueError('wrong state')
            stage = 'pong'
            ping = b'\x01' + secrets.token_bytes(8)
            packet = frame(ping)
            start = time.monotonic()
            s.sendall(packet)
            if receive(s, deadline, 9) != ping:
                raise ValueError('bad pong')
            return dict(source=source, tcp=tcp, pong=round((time.monotonic() - start) * 1000, 1), error=None)
    except (OSError, EOFError, ValueError):
        return dict(source=source, tcp=tcp, pong=None, error=stage)
