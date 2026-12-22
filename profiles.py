"""Per-user, local launcher accounts. No Minecraft or VPN credentials."""
import base64
from contextlib import closing
from dataclasses import asdict, dataclass, field
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time

from cryptography.fernet import Fernet, InvalidToken
import pyotp

from geography import Place
from tunnel import Exit
import language
from language import tr

if sys.platform == 'win32':
    import win32crypt
    import pywintypes


class ProfileError(Exception):
    pass


class NeedCode(ProfileError):
    pass


def identity(email):
    email = email.strip().casefold()
    if len(email) > 254 or not re.fullmatch(r'[^\s@:]+@[^\s@:.]+(?:\.[^\s@:.]+)+', email):
        raise ProfileError(tr('Enter a valid email address.', 'Проверь адрес почты.'))
    return hashlib.sha256(email.encode()).digest()


def derive(password, salt):
    if not 1 <= len(password) <= 256:
        raise ProfileError(tr('Enter your password.', 'Введи пароль.'))
    raw = hashlib.scrypt(password.encode(), salt=salt, n=2**17, r=8, p=1,
                         dklen=32, maxmem=192 * 1024**2)
    return Fernet(base64.urlsafe_b64encode(raw))


def seal(cipher, data):
    token = cipher.encrypt(json.dumps(data, ensure_ascii=False).encode())
    if sys.platform == 'win32':
        token = win32crypt.CryptProtectData(token, 'HYNOLAG', None, None, None, 1)
    return token


def unseal(cipher, token):
    if sys.platform == 'win32':
        try:
            token = win32crypt.CryptUnprotectData(token, None, None, None, 1)[1]
        except pywintypes.error as exc:
            raise InvalidToken from exc
    return json.loads(cipher.decrypt(token))


def verified_step(secret, code, last, now):
    if re.fullmatch('[0-9]{6}', code):
        try:
            step = pyotp.TOTP(secret).verify_and_get_timecode(code, for_time=now, valid_window=1)
            if step > last:
                return step
        except pyotp.OTPVerificationError:
            pass
    raise ProfileError(tr('Invalid or already used code. Try the next code.',
                          'Код неверный или уже использован. Дождись следующего кода.'))


def digest(code):
    return hashlib.sha256(code.strip().upper().replace('-', '').encode()).hexdigest()


@dataclass
class Session:
    account: bytes = field(repr=False)
    cipher: Fernet = field(repr=False)
    email: str = field(repr=False)
    nick: str
    enabled: bool
    place: Place | None = field(repr=False)
    remaining: int = 0
    relay: Exit | None = None


class Profiles:
    def __init__(self, path=None):
        self.path = Path(path) if path else language.FILE.with_name('profiles.db')

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=2)
        db.execute("""CREATE TABLE IF NOT EXISTS profiles (
            account BLOB PRIMARY KEY, salt BLOB NOT NULL, payload BLOB NOT NULL,
            failures INTEGER DEFAULT 0, retry INTEGER DEFAULT 0)""")
        return db

    def exists(self):
        if not self.path.exists():
            return False
        with closing(self.connect()) as db:
            return db.execute('SELECT 1 FROM profiles LIMIT 1').fetchone() is not None

    def register(self, email, nick, password):
        account = identity(email)
        nick = nick.strip()
        if not re.fullmatch(r'[\w.-]{2,24}', nick):
            raise ProfileError(tr('Nickname must have 2–24 letters, numbers, dots, - or _.',
                                  'Ник должен содержать 2–24 символа. Подойдут буквы, цифры, точка, дефис и _.'))
        if not 12 <= len(password) <= 256 or not password.strip():
            raise ProfileError(tr('Use 12 to 256 characters for the password.',
                                  'Используй от 12 до 256 символов для пароля.'))
        salt = secrets.token_bytes(16)
        cipher = derive(password, salt)
        data = dict(email=email.strip(), nick=nick, secret=None, step=-1, backup=[], place=None)
        try:
            with closing(self.connect()) as db, db:
                db.execute('INSERT INTO profiles(account,salt,payload) VALUES(?,?,?)',
                           (account, salt, seal(cipher, data)))
        except sqlite3.IntegrityError:
            raise ProfileError(tr('Email already registered here. Sign in.',
                                  'Эта почта уже зарегистрирована на ПК. Войди в профиль.')) from None
        return Session(account, cipher, data['email'], nick, False, None)

    def login(self, email, password, code=''):
        return self._access(email, password, code.strip())

    def enable(self, session, password, secret, code):
        return self._access(session.email, password, code.strip(), 'enable', secret)

    def disable(self, session, password, code):
        return self._access(session.email, password, code.strip(), 'disable')

    def _access(self, email, password, code, action='login', secret=None):
        account = identity(email)
        bad = tr('Check email and password.', 'Проверь почту и пароль.')
        with closing(self.connect()) as db, db:
            # Serialise read/verify/write, including concurrent uses of a recovery code.
            db.execute('BEGIN IMMEDIATE')
            record = db.execute('SELECT salt,payload,failures,retry FROM profiles WHERE account=?',
                                (account,)).fetchone()
            if record is None:
                derive(password, secrets.token_bytes(16))
                raise ProfileError(bad)
            salt, payload, failures, retry = record
            now = int(time.time())
            if now < retry:
                raise ProfileError(tr(f'Try again in {retry-now} s.', f'Повтори через {retry-now} с.'))
            cipher = derive(password, salt)
            codes = []
            try:
                data = unseal(cipher, payload)
                if identity(data['email']) != account:
                    raise InvalidToken
                if data['secret']:
                    if not code:
                        raise NeedCode(tr('Enter a fresh code or a recovery code.',
                                          'Введи новый код или резервный код.'))
                    if action == 'enable':
                        raise ProfileError(tr('2FA is already enabled.', '2FA уже подключена.'))
                    match = next((h for h in data['backup'] if hmac.compare_digest(h, digest(code))), None)
                    if match:
                        data['backup'].remove(match)
                    else:
                        data['step'] = verified_step(data['secret'], code, data['step'], now)
                    if action == 'disable':
                        data.update(secret=None, step=-1, backup=[])
                elif action == 'enable':
                    step = verified_step(secret, code, -1, now)
                    codes = ['-'.join(secrets.token_hex(2).upper() for _ in range(5)) for _ in range(6)]
                    data.update(secret=secret, step=step, backup=list(map(digest, codes)))
                elif action == 'disable':
                    raise ProfileError(tr('2FA is off.', '2FA отключена.'))
            except NeedCode:
                raise
            except (InvalidToken, ProfileError) as exc:
                delay = min(300, 30 * 2 ** min(4, failures - 4)) if failures >= 4 else 0
                db.execute('UPDATE profiles SET failures=failures+1, retry=? WHERE account=?',
                           (now + delay, account))
                db.commit()
                raise ProfileError(bad if isinstance(exc, InvalidToken) else str(exc)) from None
            db.execute('UPDATE profiles SET payload=?, failures=0, retry=0 WHERE account=?',
                       (seal(cipher, data), account))
            session = Session(account, cipher, data['email'], data['nick'], bool(data['secret']),
                              Place(**data['place']) if data['place'] else None, len(data['backup']),
                              Exit(**data['relay']) if data.get('relay') else None)
            return (session, codes) if action == 'enable' else session

    def remember(self, session, place, relay=None):
        # Merge into the latest record. Never restore an old OTP counter from a session.
        with closing(self.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT payload FROM profiles WHERE account=?', (session.account,)).fetchone()
            if not row:
                raise ProfileError(tr('Sign in again.', 'Войди повторно.'))
            try:
                data = unseal(session.cipher, row[0])
            except InvalidToken:
                raise ProfileError(tr('Sign in again.', 'Войди повторно.')) from None
            data['relay'] = asdict(relay) if relay else None
            data['place'] = asdict(place) if place else None
            db.execute('UPDATE profiles SET payload=? WHERE account=?',
                       (seal(session.cipher, data), session.account))
        session.place = place
        session.relay = relay
