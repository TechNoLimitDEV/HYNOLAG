from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pyotp

from geography import Place
from profiles import Profiles, NeedCode, ProfileError


class Accounts(unittest.TestCase):
    email = 'player@example.org'
    password = 'unique passphrase!'
    now = 1765300000

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Profiles(Path(tmp.name) / 'profiles.db')
        timer = patch('profiles.time.time', return_value=self.now)
        self.time = timer.start()
        self.addCleanup(timer.stop)
        self.assertFalse(self.store.exists())
        self.user = self.store.register(self.email, 'Гость_85', self.password)
        self.assertTrue(self.store.exists())

    def test_accounts(self):
        p = Place('Example', 'GB', 52.1, -2.0)
        self.store.remember(self.user, p)
        self.assertEqual(self.store.login(self.email.upper(), self.password).place, p)
        with self.assertRaises(ProfileError):
            self.store.register(self.email, 'other', self.password)
        with self.assertRaises(ProfileError):
            self.store.login(self.email, self.password + 'x')
        for email, nick, pwd in [('bad', 'abc', self.password), (self.email,'<h>',self.password),
                                 ('new@site.com', 'abc', 'short')]:
            with self.assertRaises(ProfileError):
                self.store.register(email, nick, pwd)
        other = self.store.register('two@example.org', 'Nick2', self.password)
        self.assertIsNone(other.place)
        for value in (self.email, self.password, self.user.nick, p.name):
            self.assertNotIn(value.encode(), self.store.path.read_bytes())

    def test_otp(self):
        secret = pyotp.random_base32()
        otp = pyotp.TOTP(secret)
        args = self.email, self.password
        with self.assertRaises(ProfileError):
            self.store.enable(self.user, self.password, secret, 'wrong')
        self.assertFalse(self.store.login(*args).enabled)
        active, codes = self.store.enable(self.user, self.password, secret, otp.at(self.now))
        self.assertTrue(active.enabled)
        self.assertNotIn(secret.encode(), self.store.path.read_bytes())
        self.assertNotIn(codes[0].encode(), self.store.path.read_bytes())
        with self.assertRaises(NeedCode):
            self.store.login(*args)
        with self.assertRaises(ProfileError):
            self.store.login(*args, otp.at(self.now))
        self.time.return_value += 30
        self.assertTrue(self.store.login(*args, otp.at(self.now+30)).enabled)
        self.assertEqual(self.store.login(*args, codes[0]).remaining, 5)
        self.store.remember(self.user, Place('London','GB',51,0))
        with self.assertRaises(ProfileError):
            self.store.login(*args, codes[0])
        with self.assertRaises(ProfileError):
            self.store.disable(active, self.password, 'invalid')
        self.assertFalse(self.store.disable(active, self.password, codes[1]).enabled)
        self.assertFalse(self.store.login(*args).enabled)

    def test_throttle_persists(self):
        for _ in range(5):
            with self.assertRaises(ProfileError):
                self.store.login(self.email, 'wrong')
        with self.assertRaises(ProfileError):
            Profiles(self.store.path).login(self.email, self.password)
        self.time.return_value += 31
        self.assertEqual(self.store.login(self.email, self.password).nick, 'Гость_85')
