"""离线回归检查。全部使用临时文件，不访问本机的课件。"""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from release import MANIFEST, digest, install, promote, stable_zip


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.stage, self.live = Path(tmp.name) / 'stage', Path(tmp.name) / 'live'
        self.stage.mkdir()
        self.live.mkdir()
        self.files = [Path(n) for n in ('a', 'b', 'c')]
        for f in self.files:
            (self.stage / f).write_bytes(b'new')
        (self.live / 'a').write_bytes(b'old')
        (self.live / 'personal').write_bytes(b'keep')
        self.old = {Path('a'): digest(self.live / 'a')}

    def publish(self, check=False):
        return install(self.stage, self.live, self.files, self.old, check)

    def test_check_is_read_only_and_success_is_idempotent(self):
        with self.assertRaises(SystemExit):
            self.publish(check=True)
        self.assertEqual((self.live / 'a').read_bytes(), b'old')
        self.assertFalse((self.live / 'b').exists())
        self.assertEqual(self.publish(), 3)
        self.assertEqual((self.live / 'personal').read_bytes(), b'keep')
        for f in self.files:
            (self.stage / f).write_bytes(b'new')
        self.assertEqual(self.publish(check=True), 0)

    def test_concurrent_edit_preserved(self):
        (self.live / 'c').write_bytes(b'edited')
        with self.assertRaises(RuntimeError):
            self.publish()
        self.assertEqual((self.live / 'c').read_bytes(), b'edited')
        self.assertEqual((self.live / 'a').read_bytes(), b'old')

    def test_unapproved_candidate_cannot_be_promoted(self):
        manifest = self.stage / MANIFEST
        manifest.parent.mkdir()
        manifest.write_text('{}')
        with self.assertRaisesRegex(SystemExit, '--candidate'):
            promote(self.stage)
        self.assertEqual(manifest.read_text(), '{}')
        self.assertFalse((self.stage / '发布清单.json').exists())

    def test_only_guide_and_index_are_replaced(self):
        buf = BytesIO()
        with ZipFile(buf, 'w') as z:
            z.writestr('学期目录.html', b'rc')
            z.writestr('使用说明.txt', b'rc')
            z.writestr('lesson.html', b'lesson')
            z.writestr('play.py', b'pass')
        patch_files = {'学期目录.html': b'v1', '使用说明.txt': b'v1'}
        with ZipFile(BytesIO(stable_zip(buf.getvalue(), patch_files))) as z:
            self.assertEqual(z.read('lesson.html'), b'lesson')
            self.assertEqual(z.read('play.py'), b'pass')
            for key in patch_files:
                self.assertEqual(z.read(key), patch_files[key])

    def test_mid_install_failure_restores_old_and_removes_new(self):
        replace = Path.replace
        def interrupted(path, dest):
            if path == self.stage / 'c':
                raise OSError('simulated failure')
            return replace(path, dest)
        with patch.object(Path, 'replace', interrupted), self.assertRaises(OSError):
            self.publish()
        self.assertEqual((self.live / 'a').read_bytes(), b'old')
        self.assertFalse((self.live / 'b').exists())
        self.assertEqual((self.live / 'personal').read_bytes(), b'keep')

    def test_zip_order_and_dates_do_not_change_fingerprint(self):
        def make(year):
            doc, bundle = BytesIO(), BytesIO()
            with ZipFile(doc, 'w') as z:
                z.writestr(ZipInfo('word/document.xml', (year,1,1,0,0,0)), b'text')
            entries = [('guide.docx', doc.getvalue()), ('main.py', b'pass')]
            with ZipFile(bundle, 'w') as z:
                for name, content in entries[::1 if year == 2025 else -1]:
                    z.writestr(name, content)
            return stable_zip(bundle.getvalue())
        self.assertEqual(make(2025), make(2026))


if __name__ == '__main__':
    unittest.main()
