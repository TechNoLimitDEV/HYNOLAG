"""Integration test against the public, signed GitHub Releases channel."""
import shutil
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import updates as u

with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    old=root/'app-0.0.0'
    shutil.copytree('verifier',old/'verifier')
    (root/'current.txt').write_text('0.0.0',encoding='ascii')
    print(u.install(root,'0.0.0',print))
    assert u.number(u.active(root))>=u.number(u.VERSION)
    assert (root/('app-'+u.active(root))/u.CLIENT).exists()
    print('Public release update OK:',u.active(root))
