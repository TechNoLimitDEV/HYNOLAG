"""Generate metadata from the bytes that will be shipped."""
from pathlib import Path
import hashlib, json, sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from updates import VERSION, number, LIMIT
number(VERSION)
asset=Path('dist/HYNOLAG.update')
assert 0<asset.stat().st_size<=LIMIT
with asset.open('rb') as fh:
    body=dict(version=VERSION, target='windows-x64', format=1, bytes=asset.stat().st_size,
              sha256=hashlib.file_digest(fh,'sha256').hexdigest())
Path('dist/update.json').write_text(json.dumps(body,sort_keys=True),encoding='ascii')
