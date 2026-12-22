"""Install authenticated releases alongside a live client, without replacing running files."""
from __future__ import annotations
from language import tr

import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.parse import urlparse
from urllib.request import build_opener, Request, HTTPRedirectHandler
import zipfile

from version import VERSION

REPO = 'TechNoLimitDEV/HYNOLAG'
BASE = 'https://github.com/' + REPO + '/releases/'
IDENTITY = 'https://github.com/' + REPO + '/.github/workflows/windows.yml@refs/heads/main'
LIMIT = 240 * 1024**2
UNPACK = 900 * 1024**2
CLIENT = 'HYNOLAG-Client.exe'
HIDDEN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def number(version):
    if not isinstance(version, str) or not re.fullmatch(r'(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}', version):
        raise ValueError('invalid version')
    return tuple(map(int,version.split('.')))


class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts=urlparse(newurl)
        if parts.scheme!='https' or parts.netloc not in {
                'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}:
            raise ValueError('unexpected redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def fetch(url, dest, limit):
    if not url.startswith(BASE):
        raise ValueError('unknown channel')
    req=Request(url,headers={'User-Agent':'HYNOLAG/'+VERSION})
    with build_opener(ReleaseRedirect).open(req, timeout=18) as response, dest.open('xb') as f:
        total=0
        while chunk:=response.read(256*1024):
            total+=len(chunk)
            if total>limit:
                raise ValueError('size limit')
            f.write(chunk)


def verify(directory, verifier):
    """Use packaged GitHub CLI and trust roots. Do not consume the user's credentials."""
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('GH_', 'GITHUB_'))}
    env.update(GH_CONFIG_DIR=str(directory/'gh-config'), GH_NO_UPDATE_NOTIFIER='1',
               GH_PROMPT_DISABLED='1',GH_HOST='github.com')
    result=subprocess.run([str(verifier/'gh.exe'),'attestation','verify','update.json',
        '--repo', REPO, '--bundle', 'update.sigstore.json',
        '--custom-trusted-root',str(verifier/'trusted_root.jsonl'),
        '--cert-identity', IDENTITY, '--deny-self-hosted-runners', '--hostname','github.com'],
        cwd=directory,env=env,stdin=subprocess.DEVNULL, capture_output=True,
        creationflags=HIDDEN, timeout=45)
    if result.returncode:
        if os.environ.get('GITHUB_ACTIONS')=='true':print(result.stderr.decode(errors='replace')[-1600:])
        raise ValueError('unverified release')


def unpack(payload, target):
    total=0
    with zipfile.ZipFile(payload) as z:
        if len(z.infolist())>10000:
            raise ValueError('too many files')
        for member in z.infolist():
            name=PureWindowsPath(member.filename)
            if (not name.parts or name.anchor or '..' in name.parts or ':' in member.filename
                    or any(s.endswith((' ','.')) for s in name.parts)
                    or name.is_reserved() or stat.S_ISLNK(member.external_attr >> 16)):
                raise ValueError('invalid path')
            total+=member.file_size
            if total>UNPACK:
                raise ValueError('unpacked size limit')
            out=target.joinpath(*name.parts)
            if member.is_dir():
                continue
            out.parent.mkdir(parents=True,exist_ok=True)
            with z.open(member) as a, out.open('xb') as b:
                shutil.copyfileobj(a,b)
    if not (target/CLIENT).is_file() or not (target/'verifier/gh.exe').is_file():
        raise ValueError('incomplete package')


def smoke(folder):
    subprocess.run([str(folder/CLIENT),'--smoke'],check=True,cwd=folder,timeout=60,
                   creationflags=HIDDEN,env={**os.environ,'QT_QPA_PLATFORM':'offscreen',
                                            'PYINSTALLER_RESET_ENVIRONMENT':'1'})


def active(root):
    version=(root/'current.txt').read_text(encoding='ascii').strip()
    number(version)
    return version


def install(root, current, notify):
    if active(root)!=current:
        return tr('A new version is already staged', 'Новая версия уже подготовлена')
    with tempfile.TemporaryDirectory(prefix='.hyno-',dir=root) as folder:
        tmp=Path(folder)
        manifest=tmp/'update.json'
        fetch(BASE+'latest/download/update.json',manifest,16384)
        data=json.loads(manifest.read_bytes())
        version=data['version']
        if number(version)<=number(current):
            return tr('Up to date', 'Установлена актуальная версия')
        release=BASE+'download/v'+version+'/'
        fetch(release+'update.sigstore.json',tmp/'update.sigstore.json',2*1024**2)
        verify(tmp,root/('app-'+current)/'verifier')
        if data.get('format')!=1 or data.get('target')!='windows-x64':
            raise ValueError('unsupported channel')
        if not (0<data['bytes']<=LIMIT and re.fullmatch('[a-f0-9]{64}',data['sha256'])):
            raise ValueError('invalid manifest')
        if shutil.disk_usage(root).free < UNPACK+LIMIT:
            return tr('Free 1.2 GB for the update', 'Для обновления освободи 1,2 ГБ на диске')
        notify(tr('Downloading version ', 'Загружаю версию ')+version+'…')
        asset=tmp/'HYNOLAG.update'
        fetch(release+'HYNOLAG.update', asset, data['bytes'])
        with asset.open('rb') as f:
            digest=hashlib.file_digest(f,'sha256').hexdigest()
        if asset.stat().st_size!=data['bytes'] or digest!=data['sha256']:
            raise ValueError('digest mismatch')
        new=tmp/'app'
        unpack(asset,new)
        notify(tr('Testing the new version…', 'Проверяю запуск новой версии…'))
        smoke(new)
        if active(root)!=current:
            return tr('Another instance installed the update', 'Другая копия уже установила обновление')
        final=root/('app-'+version)
        new.rename(final)
        try:
            pointer=tmp/'current.txt'
            pointer.write_text(version,encoding='ascii')
            previous=tmp/'previous.txt'
            previous.write_text(current,encoding='ascii')
            os.replace(previous,root/'previous.txt')
            os.replace(pointer,root/'current.txt')
        except OSError:
            final.rename(new)
            raise
    return tr('Version ', 'Версия ')+version+tr(' is ready for the next launch', ' готова к следующему запуску')


def background(notify):
    try:
        root=Path(sys.executable).resolve().parent.parent
        notify(install(root, VERSION, notify))
    except Exception:
        notify(tr('Update deferred. Will retry automatically.', 'Обновление отложено. Повторим автоматически.'))
