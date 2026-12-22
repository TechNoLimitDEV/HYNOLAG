"""Public SSTP directory and per-user Windows split tunnels for Hypixel."""
from contextlib import contextmanager
from dataclasses import dataclass, field
from html.parser import HTMLParser
import ipaddress
import os
from pathlib import Path
import re
import secrets
import subprocess
from urllib.request import build_opener, HTTPRedirectHandler, Request

from language import tr
from version import VERSION

DIRECTORY = 'https://www.vpngate.net/en/'
ENDPOINT = r'[a-z0-9][a-z0-9-]{0,61}\.opengw\.net(?::[0-9]{1,5})?'


class Unavailable(RuntimeError):
    pass


class RestoreError(RuntimeError):
    pass


@dataclass(frozen=True)
class Exit:
    city: str  # Location key. The public directory only advertises countries.
    nickname: str  # Fully qualified SSTP endpoint, including nonstandard port.
    mbps: float = field(default=0, compare=False)
    sessions: int = field(default=0, compare=False)

    def __str__(self):
        return f'{self.city} / {self.nickname}'


class Directory(HTMLParser):
    """Read advertised SSTP endpoints only. Never load relay config files."""
    def __init__(self):
        super().__init__()
        self.rows = []
        self.line = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.line = []

    def handle_data(self, data):
        if self.line is not None:
            self.line.append(data)

    def handle_endtag(self, tag):
        if tag == 'tr' and self.line is not None:
            self.rows.append(' '.join(' '.join(self.line).split()))
            self.line = None


def valid_host(host):
    return bool(re.fullmatch(ENDPOINT, host)) and 0 < int(host.partition(':')[2] or 443) <= 65535


def candidates(html):
    from geography import COUNTRY
    doc = Directory()
    doc.feed(html)
    names = {name.casefold(): name for name in COUNTRY}
    names.update({'united states': 'United States', 'korea republic of': 'South Korea',
                  'korea, republic of': 'South Korea', 'russian federation':'Russia',
                  'viet nam':'Vietnam', 'taiwan, province of china':'Taiwan'})
    result = {}
    for line in doc.rows:
        text = line.casefold()
        if 'academic use only' in text or 'no gaming' in text:
            continue
        advertised = re.search(r'\bsstp\s+hostname\s*:\s*([^\s]+)', text)
        if not advertised or not valid_host(advertised[1]):
            continue
        host = advertised[1]
        country, sep, _ = text.partition(host.partition(':')[0])
        if not sep or len(country)>100:
            continue
        key = names.get(country.strip())
        if key is None:
            continue
        speed = re.search(r'\b([\d.,]{1,12})\s*mbps', text)
        sessions = re.search(r'\b(\d{1,7})\s+sessions?', text)
        try:
            rate = float(speed[1].replace(',','')) if speed else 0
        except ValueError:
            rate = 0
        result[host] = Exit(key, host, rate, int(sessions[1]) if sessions else 0)
    return list(result.values())


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def directory():
    req = Request(DIRECTORY, headers={'User-Agent':'HYNOLAG/'+VERSION, 'Accept':'text/html'})
    try:
        with build_opener(NoRedirect).open(req, timeout=10) as response:
            raw = response.read(4_000_001)
            if len(raw)>4_000_000:
                raise ValueError
            nodes = candidates(raw.decode('utf-8',errors='replace'))
    except (OSError,ValueError) as exc:
        raise Unavailable(tr('VPN Gate unavailable. Retry or use the direct connection.',
                             'Каталог VPN Gate недоступен. Повтори или играй напрямую.')) from exc
    if not nodes:
        raise Unavailable(tr('No compatible SSTP relays found. Refresh later.',
                             'Нет совместимых узлов SSTP. Обнови список позже.'))
    return nodes


def shortlist(nodes):
    choices = []
    for node in nodes:
        if node.city not in [n.city for n in choices]:
            choices.append(node)
    return choices[:3]


# All application-controlled arguments are data in the child process environment.
# The static command never interpolates directory text or a user's credentials.
SCRIPT = r"""
$ErrorActionPreference='Stop'
$name=$env:HNL_NAME
$server=$env:HNL_ENDPOINT
$ips=$env:HNL_IPS -split ','
$ras=Join-Path $env:SystemRoot 'System32\rasdial.exe'
function Get-OwnProfile {
    $vpn=Get-VpnConnection | Where-Object { $_.Name -eq $name }
    if ($vpn -and ($vpn.ServerAddress -ne $server -or $vpn.TunnelType -ne 'Sstp' -or !$vpn.SplitTunneling)) { throw 'Profile changed' }
    return $vpn
}
function Test-GameRoute {
    $vpn=Get-OwnProfile
    if (!$vpn -or $vpn.ConnectionStatus -ne 'Connected') { return $false }
    foreach ($ip in $ips) {
        $route=Find-NetRoute -RemoteIPAddress $ip | Where-Object { $_.DestinationPrefix -eq "$ip/32" -and $_.InterfaceAlias -eq $name }
        if (!$route) { return $false }
    }
    return $true
}
switch ($env:HNL_MODE) {
    'setup' {
        if (Get-OwnProfile) { throw 'Name conflict' }
        Add-VpnConnection -Name $name -ServerAddress $server -TunnelType Sstp -SplitTunneling -AuthenticationMethod MSChapv2 -EncryptionLevel Required -Force | Out-Null
        foreach ($ip in $ips) {
            Add-VpnConnectionRoute -ConnectionName $name -DestinationPrefix "$ip/32" -RouteMetric 1 | Out-Null
        }
        if (!(Get-OwnProfile)) { throw 'Profile missing' }
    }
    'dial' {
        if (!(Get-OwnProfile)) { throw 'Profile missing' }
        & $ras $name vpn vpn | Out-Null
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        for ($i=0; $i -lt 6; $i++) {
            if (Test-GameRoute) { exit 0 }
            Start-Sleep -Milliseconds 500
        }
        throw 'No verified route'
    }
    'check' { if (!(Test-GameRoute)) { throw 'Route changed' } }
    'remove' {
        $vpn=Get-OwnProfile
        if (!$vpn) { exit 0 }
        if ($vpn.ConnectionStatus -ne 'Disconnected') {
            & $ras $name /disconnect | Out-Null
            for ($i=0; $i -lt 10; $i++) {
                if ((Get-OwnProfile).ConnectionStatus -eq 'Disconnected') { break }
                Start-Sleep -Milliseconds 400
            }
        }
        Remove-VpnConnection -Name $name -Force
        if (Get-OwnProfile) { throw 'Disconnect failed' }
    }
    default { throw 'Unknown action' }
}
"""


class Client:
    def __init__(self):
        self.node = None
        self.name = None
        self.addresses = ()

    def _run(self, mode):
        if os.name != 'nt':
            raise Unavailable(tr('SSTP needs Windows 10 or 11.', 'Для SSTP нужна Windows 10 или 11.'))
        exe = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
        env = dict(os.environ, HNL_NAME=self.name, HNL_ENDPOINT=self.node.nickname,
                   HNL_IPS=','.join(self.addresses), HNL_MODE=mode)
        try:
            proc = subprocess.run([str(exe),'-NoLogo','-NoProfile','-NonInteractive','-Command',SCRIPT],
                                  env=env, cwd=exe.parent, stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=65 if mode=='dial' else 30,
                                  creationflags=subprocess.CREATE_NO_WINDOW, shell=False)
        except (OSError,subprocess.TimeoutExpired) as exc:
            raise Unavailable(tr('Windows VPN did not respond.', 'VPN Windows не ответил вовремя.')) from exc
        if proc.returncode:
            raise Unavailable(tr(f'SSTP failed ({mode}, {proc.returncode}). Try a different relay.',
                                 f'Ошибка SSTP ({mode}, {proc.returncode}). Выбери другой узел.'))

    def check(self,node=None):
        if self.node != node:
            raise Unavailable(tr('Connection state changed.', 'Состояние подключения изменилось.'))
        if node:
            self._run('check')

    def connect(self,node,addresses):
        self.check()
        if (not valid_host(node.nickname) or not 1<=len(addresses)<=32
                or not all(ipaddress.IPv4Address(ip).is_global for ip in addresses)):
            raise Unavailable(tr('Invalid destination.', 'Недопустимый адрес.'))
        self.name='HYNOLAG-'+secrets.token_hex(8)
        self.node=node
        self.addresses=tuple(addresses)
        try:
            self._run('setup')
            self._run('dial')
        except BaseException:
            self.restore()
            raise

    def restore(self):
        if self.node:
            try:
                self._run('remove')
            except Unavailable as exc:
                raise RestoreError(tr('Check Windows VPN and remove ', 'Проверь VPN в Windows и удали ')+self.name) from exc
            self.node=None
            self.addresses=()

    @contextmanager
    def temporary(self,node,addresses):
        self.connect(node,addresses)
        try:
            yield
        finally:
            self.restore()
