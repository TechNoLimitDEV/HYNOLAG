"""Run a full offline upgrade on a hosted Windows runner, including signature validation."""
import shutil
import sys
sys.stdout.reconfigure(encoding='utf-8')
import tempfile
from pathlib import Path
from unittest.mock import patch
import subprocess

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import updates as u

dist=root/'dist'
new=dist/'HYNOLAG'/('app-'+u.VERSION)
with tempfile.TemporaryDirectory() as d:
    install=Path(d)/'Тест с пробелами'
    old=install/'app-0.0.0'
    shutil.copytree(new/'verifier',old/'verifier')
    (install/'current.txt').write_text('0.0.0',encoding='ascii')
    shutil.copyfile(dist/'HYNOLAG'/'HYNOLAG.exe',install/'HYNOLAG.exe')
    def local(url,target,limit):
        assert url.startswith(u.BASE)
        shutil.copyfile(dist/target.name,target)
    with patch('updates.fetch',side_effect=local):
        print(u.install(install,'0.0.0',print))
    assert u.active(install)==u.VERSION
    subprocess.run([str(install/'HYNOLAG.exe'),'--smoke'],check=True,timeout=70)
    print('Verified signed update, activation and subsequent launch.')
