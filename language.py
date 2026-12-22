"""One per-user language preference shared by Setup, Qt and CMD."""
import os
from pathlib import Path
import tempfile

FILE = Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.config')/'HYNOLAG'/'language.txt'


def read():
    try:
        if FILE.read_bytes().strip() == b'ru':
            return 'ru'
    except OSError:
        pass
    return 'en'


current = read()


def tr(english, russian):
    return russian if current == 'ru' else english


def choose(code, save=True):
    global current
    if code not in ('en', 'ru'):
        raise ValueError('Unsupported language')
    current = code
    if save:
        try:
            FILE.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=FILE.parent,delete=False) as f:
                f.write(code.encode('ascii'))
            os.replace(f.name, FILE)
        except OSError:
            return False
    return True
