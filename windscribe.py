"""Small adapter for the Windows desktop client's documented command line."""
from language import tr
import os
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from contextlib import contextmanager


class Unavailable(RuntimeError):
    pass


class RestoreError(RuntimeError):
    pass


@dataclass(frozen=True)
class Exit:
    city: str
    nickname: str

    def __str__(self):
        return f'{self.city} / {self.nickname}'


# Narrow list of cities. Use the user's client for actual availability.
CITIES = ('New York', 'Toronto', 'Chicago', 'Montreal', 'Washington DC',
          'New Jersey', 'Boston', 'Buffalo', 'Cleveland', 'Detroit',
          'Atlanta', 'Miami', 'Dallas', 'Seattle', 'Vancouver', 'Los Angeles')


def candidates(text):
    from geography import COORDS
    result = []
    for line in text.splitlines():
        fields = line.strip().split(' - ', 2)
        if len(fields) != 3:
            continue
        region, city, nick = fields
        if not re.fullmatch(r'(?:US|USA|United States|Canada|CA)(?: (?:East|West|Central))?', region, re.I):
            continue
        nick = nick.removesuffix(' (10 Gbps)').strip()
        # Ignore Pro, Disabled, and unknown annotations. No shell is used.
        if city not in COORDS or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9 .'-]{0,48}", nick):
            continue
        if nick.lower() in {'best', 'static', 'wireguard', 'tcp', 'udp', 'ikev2'}:
            continue
        node = Exit(city, nick)
        if node not in result:
            result.append(node)
    return sorted(result, key=lambda x: CITIES.index(x.city) if x.city in CITIES else len(CITIES))


def shortlist(nodes):
    choices = []
    for node in nodes:
        if node.city not in [n.city for n in choices]:
            choices.append(node)
    return choices[:3]


class Client:
    def __init__(self):
        base = os.environ.get('ProgramW6432') or os.environ.get('ProgramFiles', r'C:\Program Files')
        self.path = Path(base) / 'Windscribe' / 'windscribe-cli.exe'
        if os.name != 'nt' or not self.path.is_file():
            raise Unavailable(tr('Windscribe for Windows was not found. Install the client or try a manual test.', 'Не найден Windscribe для Windows. Установи клиент или выбери ручной тест.'))

    def call(self, *args):
        try:
            proc = subprocess.run([str(self.path), *args], shell=False, stdin=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, timeout=45, cwd=self.path.parent)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Unavailable(tr('Windscribe timed out.', 'Windscribe не ответил вовремя.')) from exc
        if proc.returncode:
            raise Unavailable(tr('Windscribe rejected the command. Check your sign-in and node availability.', 'Windscribe отклонил команду. Проверь вход и доступность узла.'))
        return proc.stdout.decode('utf-8', errors='replace')

    def check(self, node=None):
        items = {}
        for line in self.call('status').splitlines():
            key, _, val = line.partition(':')
            items[key.strip()] = val.strip()
        if items.get('Login') != 'Logged in':
            raise Unavailable(tr('Sign in to Windscribe. For older CLI formats, try the manual test.', 'Войди через Windscribe. Для старого формата CLI используй ручной тест.'))
        if node is None:
            if items.get('Connection') != 'Disconnected':
                raise Unavailable(tr('Disconnect the VPN yourself first. HYNOLAG left your connection unchanged.', 'Сначала отключи VPN самостоятельно. HYNOLAG оставил текущее подключение как есть.'))
        elif (items.get('Connection') != 'Connected to ' + node.city or
              not items.get('IP', '').endswith('(VPN)')):
            raise Unavailable(tr('Could not verify the VPN city and status.', 'Не удалось подтвердить город и состояние VPN.'))

    def connect(self, node):
        self.call('connect', node.nickname)
        for _ in range(6):
            time.sleep(2)
            try:
                self.check(node)
                return
            except Unavailable:
                pass
        raise Unavailable(tr('VPN connection in the selected city was not confirmed.', 'Нет подтверждения VPN в выбранном городе.'))

    def restore(self):
        try:
            self.call('disconnect')
        except Unavailable:
            pass  # Some versions return non-zero if already disconnected.
        for _ in range(4):
            time.sleep(1)
            try:
                self.check()
                return
            except Unavailable:
                pass
        raise RestoreError(tr('Disconnection could not be verified. Check Windscribe and disconnect manually.', 'Не удалось подтвердить отключение. Проверь Windscribe и отключи VPN вручную.'))

    @contextmanager
    def temporary(self, node):
        self.check()
        try:
            self.connect(node)
            yield
        finally:
            self.restore()
