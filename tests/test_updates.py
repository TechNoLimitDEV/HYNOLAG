import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import updates as u


class UpdateTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory(dir='.')
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name).resolve()
        (self.root/'current.txt').write_text('0.2.0')
        self.payload=self.root/'payload.zip'
        with zipfile.ZipFile(self.payload,'w') as f:
            f.writestr(u.CLIENT,b'test')
            f.writestr('verifier/gh.exe',b'fixture')
        data=self.payload.read_bytes()
        self.meta={'format':1,'version':'0.3.0','bytes':len(data),
                   'sha256':hashlib.sha256(data).hexdigest(),'target':'windows-x64'}
        def fake(url,dest,limit):
            self.assertTrue(url.startswith(u.BASE))
            dest.write_bytes(json.dumps(self.meta).encode() if dest.name=='update.json' else data)
        for key in ('fetch','smoke','verify'):
            mock=patch.object(u,key)
            setattr(self,key,mock.start())
            self.addCleanup(mock.stop)
        self.fetch.side_effect=fake

    def install(self):
        return u.install(self.root,'0.2.0',lambda _:None)

    def test_atomically_switch(self):
        self.install()
        self.assertEqual(u.active(self.root),'0.3.0')
        self.assertEqual((self.root/'previous.txt').read_text(),'0.2.0')
        self.verify.assert_called_once()
        self.smoke.assert_called_once()

    def test_old_version(self):
        self.meta['version']='0.1.9'
        self.install()
        self.verify.assert_not_called()
        self.smoke.assert_not_called()
        self.assertEqual(u.active(self.root),'0.2.0')

    def test_invalid_identity(self):
        self.verify.side_effect=ValueError()
        with self.assertRaises(ValueError):self.install()
        self.smoke.assert_not_called()
        self.assertEqual(u.active(self.root),'0.2.0')

    def test_corrupt_bytes(self):
        self.meta['sha256']='1'*64
        with self.assertRaises(ValueError):self.install()
        self.smoke.assert_not_called()
        self.assertEqual(u.active(self.root),'0.2.0')

    def test_launch_failure(self):
        self.smoke.side_effect=OSError()
        with self.assertRaises(OSError):self.install()
        self.assertEqual(u.active(self.root),'0.2.0')
        self.assertFalse((self.root/'app-0.3.0').exists())

    def test_bad_path(self):
        for name in ('../outside','C:/outside','file:stream','CON','name.'):
            with zipfile.ZipFile(self.payload,'w') as z:z.writestr(name,b'test')
            with self.assertRaises(ValueError):u.unpack(self.payload,self.root/'app')

    def test_bad_versions(self):
        for text in ['a','01.1.0','1.2.3-beta','0.1','../version','1.2.3\n']:
            with self.assertRaises(ValueError):u.number(text)
