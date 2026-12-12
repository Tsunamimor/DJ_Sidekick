"""Tests for shared/checksum_check.py.

Uses only temporary folders created by the tests - never the music or test library.
Run with:  python -m unittest discover -s shared/tests -v
"""

import ast
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SHARED = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SHARED))

import checksum_check as cc  # noqa: E402


class ChecksumTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.root = tmp / "library"
        (self.root / "Artist" / "Album").mkdir(parents=True)
        self.files = {
            "Artist/Album/01 Track.mp3": b"fake audio one",
            "Artist/Album/02 Trück ünïcode.flac": b"fake audio two",
            "Artist/Album/cover.jpg": b"fake image",
            "loose.m4a": b"",
        }
        for rel, data in self.files.items():
            (self.root / rel).write_bytes(data)
        self.db = tmp / "data" / "test.sqlite"
        self.out = io.StringIO()
        # Keep reports inside the temp folder, not the real data/ folder.
        patcher = mock.patch.object(cc, "CHECKSUM_DIR", tmp / "data")
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def make_baseline(self):
        self.assertEqual(cc.baseline(self.root, self.db, out=self.out), cc.EXIT_OK)

    def test_baseline_records_every_file(self):
        self.make_baseline()
        result = cc.compare(self.root, self.db, out=self.out)
        self.assertEqual(result.total, len(self.files))
        self.assertTrue(result.clean)

    def test_unchanged_library_passes(self):
        self.make_baseline()
        self.assertEqual(cc.check("test", self.root, self.db, out=self.out), cc.EXIT_OK)

    def test_changed_contents_fail(self):
        self.make_baseline()
        (self.root / "Artist/Album/01 Track.mp3").write_bytes(b"fake audio ONE")
        result = cc.compare(self.root, self.db, out=self.out)
        self.assertEqual(result.changed, ["Artist/Album/01 Track.mp3 (contents changed)"])
        self.assertEqual(cc.check("test", self.root, self.db, out=self.out), cc.EXIT_CHANGED)
        self.assertIn("STOP WORK", self.out.getvalue())

    def test_date_only_change_fails(self):
        self.make_baseline()
        p = self.root / "Artist/Album/cover.jpg"
        st = p.stat()
        os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000_000))
        result = cc.compare(self.root, self.db, out=self.out)
        self.assertEqual(result.changed, ["Artist/Album/cover.jpg (date changed, contents same)"])

    def test_missing_file_fails(self):
        self.make_baseline()
        (self.root / "loose.m4a").unlink()
        result = cc.compare(self.root, self.db, out=self.out)
        self.assertEqual(result.missing, ["loose.m4a"])
        self.assertFalse(result.clean)

    def test_new_file_fails(self):
        self.make_baseline()
        (self.root / "extra.mp3").write_bytes(b"new")
        result = cc.compare(self.root, self.db, out=self.out)
        self.assertEqual(result.new, ["extra.mp3"])
        self.assertFalse(result.clean)

    def test_finished_baseline_is_not_replaced_without_force(self):
        self.make_baseline()
        with self.assertRaises(cc.ChecksumError):
            cc.baseline(self.root, self.db, out=self.out)
        # --force replaces it and picks up the change.
        (self.root / "loose.m4a").write_bytes(b"changed")
        self.assertEqual(cc.baseline(self.root, self.db, force=True, out=self.out), cc.EXIT_OK)
        self.assertTrue(cc.compare(self.root, self.db, out=self.out).clean)

    def test_check_without_baseline_is_an_error(self):
        with self.assertRaises(cc.ChecksumError):
            cc.compare(self.root, self.db, out=self.out)

    def test_stopped_baseline_resumes(self):
        real = cc.fingerprint
        calls = {"n": 0}

        def stop_after_two(path):
            calls["n"] += 1
            if calls["n"] > 2:
                raise KeyboardInterrupt
            return real(path)

        with mock.patch.object(cc, "fingerprint", side_effect=stop_after_two):
            self.assertEqual(cc.baseline(self.root, self.db, out=self.out), cc.EXIT_ERROR)
        with self.assertRaises(cc.ChecksumError):  # not finished yet, so check refuses
            cc.compare(self.root, self.db, out=self.out)

        with mock.patch.object(cc, "fingerprint", wraps=real) as spy:
            self.assertEqual(cc.baseline(self.root, self.db, out=self.out), cc.EXIT_OK)
            self.assertEqual(spy.call_count, len(self.files) - 2)  # only the rest hashed
        self.assertTrue(cc.compare(self.root, self.db, out=self.out).clean)

    def test_files_are_not_modified_by_baseline_or_check(self):
        before = {rel: (self.root / rel).stat().st_mtime_ns for rel in self.files}
        self.make_baseline()
        cc.check("test", self.root, self.db, out=self.out)
        after = {rel: (self.root / rel).stat().st_mtime_ns for rel in self.files}
        self.assertEqual(before, after)


class NoWriteModeTests(unittest.TestCase):
    """Rule 1: the checksum code may only open files with mode 'rb'."""

    def test_every_open_call_is_read_binary(self):
        source = (SHARED / "checksum_check.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        opens = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
                if name == "open":
                    mode = node.args[1] if len(node.args) >= 2 else None
                    for kw in node.keywords:
                        if kw.arg == "mode":
                            mode = kw.value
                    self.assertIsInstance(mode, ast.Constant, "open() without explicit mode")
                    opens.append(mode.value)
                self.assertNotIn(name, {"remove", "unlink", "rename", "replace", "rmtree", "move"})
        self.assertTrue(opens)
        self.assertEqual(set(opens), {"rb"})


if __name__ == "__main__":
    unittest.main()
