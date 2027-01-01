"""Offline tests. Neither HTTP nor Git fetch may contact the network."""
import contextlib
import io
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_skill as updater


class Installation(unittest.TestCase):
    def mock(self, name, **kwargs):
        p = patch.object(updater, name, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "副本"
        self.root.mkdir()
        self.mock("ROOT", new=self.root)
        self.mock("state_dir", return_value=self.root.parent / "state")
        self.remote = self.mock("latest", return_value=(2027, 1, 10))
        self.fetch = self.mock("fetch", side_effect=AssertionError("unexpected fetch"))
        self.marker = self.root / "VERSION"
        self.marker.write_bytes(b"2027.1.2\n")

    def cmd(self, *args, code=0):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = updater.main(args)
        self.assertEqual(result, code, output.getvalue())
        return output.getvalue()


class Policy(Installation):
    def test_cache_and_modes(self):
        self.assertIn("2027.1.10", self.cmd("--startup"))
        self.assertFalse(self.cmd("--startup"))
        self.remote.assert_called_once()
        self.assertIn("新版", self.cmd("--check"))
        self.cmd("--set-mode", "off")
        self.assertFalse(self.cmd("--startup"))
        self.assertEqual(self.remote.call_count, 2)
        self.assertIn("新版", self.cmd("--check"))
        self.cmd("--set-mode", "notify")
        self.assertIn("新版", self.cmd("--startup"))

    def test_offline_then_recover(self):
        self.remote.side_effect = TimeoutError
        with patch.object(updater.time, "time", return_value=10000) as clock:
            self.assertFalse(self.cmd("--startup"))
            self.remote.assert_called_once()
            clock.return_value += 899
            self.assertFalse(self.cmd("--startup"))
            self.remote.assert_called_once()
            clock.return_value += 1
            self.remote.side_effect = None
            self.assertIn("新版", self.cmd("--startup"))
            clock.return_value += 86399
            self.assertFalse(self.cmd("--startup"))
            clock.return_value += 1
            self.assertIn("新版", self.cmd("--startup"))

    def test_archive_never_overwritten(self):
        self.cmd("--set-mode", "auto")
        self.assertIn("ZIP", self.cmd("--startup"))
        self.assertIn("ZIP", self.cmd("--apply", code=1))
        self.assertEqual(self.marker.read_bytes(), b"2027.1.2\n")

    def test_no_downgrade(self):
        self.remote.return_value = (2027, 1, 1)
        self.assertIn("无更高版本", self.cmd("--apply"))

    def test_public_endpoint_and_format(self):
        with patch.object(updater.http.client, "HTTPSConnection") as ctor:
            con = ctor.return_value
            res = con.getresponse.return_value
            res.status = 302
            check = self._original_latest
            with self.assertRaises(OSError):
                check()
            self.assertEqual([a.args[0] for a in ctor.call_args_list],
                             ["api.github.com", "raw.githubusercontent.com"])
            self.assertEqual(con.request.call_args_list[0].args,
                             ("GET", "/repos/kk-aau/flatfold-atlas/contents/VERSION?ref=main"))
            self.assertEqual(con.request.call_args_list[1].args,
                             ("GET", "/kk-aau/flatfold-atlas/main/VERSION"))
            for args in con.request.call_args_list:
                self.assertEqual(set(args.kwargs["headers"]), {"Accept", "User-Agent"})
            res.status = 200
            res.read.return_value = b"2027.1.10\r\n"
            self.assertEqual(check(), (2027, 1, 10))
            for data in (b"", b"1.2", b"1.2.3\nexec", b"1.2.3;exit"):
                res.read.return_value = data
                with self.assertRaises(updater.Skip):
                    check()

    def test_official_fallback_and_bad_marker(self):
        with patch.object(updater.http.client, "HTTPSConnection") as ctor:
            con = ctor.return_value
            con.request.side_effect = [ConnectionResetError(), None]
            response = con.getresponse.return_value
            response.status = 200
            response.read.return_value = b"2027.1.10\n"
            self.assertEqual(self._original_latest(), (2027, 1, 10))
            self.assertEqual(con.close.call_count, 2)
            con.request.side_effect = None
            response.read.return_value = b"unexpected"
            with self.assertRaises(updater.Skip):
                self._original_latest()
            self.assertEqual(con.close.call_count, 3)

    _original_latest = staticmethod(updater.latest)


@unittest.skipUnless(shutil.which("git"), "Git unavailable")
class Clone(Installation):
    def setUp(self):
        super().setUp()
        g = updater.git
        g("init", "-b", "main")
        g("config", "user.name", "Tester")
        g("config", "user.email", "tester@example.invalid")
        g("remote", "add", "origin", updater.ORIGIN)
        (self.root / ".gitignore").write_bytes(b"private\n")
        self.old = self.commit("start")
        g("switch", "-c", "release")
        self.marker.write_bytes(b"2027.1.10\n")
        (self.root / "private").write_bytes(b"upstream")
        g("add", "-f", "private")
        self.new = self.commit("release")
        g("switch", "main")
        self.fetch.side_effect = None
        self.fetch.return_value = self.new

    def commit(self, message):
        updater.git("add", ".")
        updater.git("commit", "-m", message)
        return updater.git("rev-parse", "HEAD").decode()

    def test_auto(self):
        self.cmd("--set-mode", "auto")
        self.cmd("--check")
        self.fetch.assert_not_called()
        self.assertIn(self.new[:12], self.cmd("--startup"))
        self.assertEqual(updater.ready(), self.new)
        self.assertFalse(self.cmd("--startup"))

    def test_manual(self):
        self.assertIn(self.new[:12], self.cmd("--apply"))
        self.assertEqual(updater.ready(), self.new)

    def test_dirty(self):
        (self.root / "draft").write_bytes(b"work")
        self.cmd("--apply", code=1)
        updater.git("add", "draft")
        self.cmd("--apply", code=1)
        self.fetch.assert_not_called()

    def test_diverged(self):
        (self.root / "draft").write_bytes(b"work")
        head = self.commit("local")
        self.assertIn("无法快进", self.cmd("--apply", code=1))
        self.assertEqual(updater.ready(), head)

    def test_ignored(self):
        private = self.root / "private"
        private.write_bytes(b"mine")
        self.cmd("--apply", code=1)
        self.assertEqual(private.read_bytes(), b"mine")
        self.assertEqual(updater.ready(), self.old)

    def test_unsafe_source(self):
        g = updater.git
        g("switch", "-c", "dev")
        self.cmd("--apply", code=1)
        g("switch", "main")
        g("remote", "set-url", "origin", "https://example.invalid")
        self.cmd("--apply", code=1)
        g("remote", "set-url", "origin", updater.ORIGIN)
        g("config", "url.https://example.invalid/.insteadOf", "https://github.com/")
        self.cmd("--apply", code=1)
        self.fetch.assert_not_called()

    def test_changed_during_fetch(self):
        def edit():
            self.marker.write_bytes(b"local edit")
            return self.new

        self.fetch.side_effect = edit
        self.cmd("--apply", code=1)
        self.assertEqual(self.marker.read_bytes(), b"local edit")
        self.assertEqual(updater.git("rev-parse", "HEAD").decode(), self.old)

    def test_wrong_release(self):
        self.remote.return_value = (2027, 1, 11)
        self.assertIn("不一致", self.cmd("--apply", code=1))
        self.assertEqual(updater.ready(), self.old)


class Transport(unittest.TestCase):
    def test_git_fetch(self):
        with patch.object(updater.subprocess, "run") as run:
            run.return_value.stdout = b"a" * 40
            self.assertEqual(updater.fetch(), "a" * 40)
            call = run.call_args_list[0]
            self.assertEqual(call.args[0][-2:], [
                "https://github.com/kk-aau/flatfold-atlas.git", "refs/heads/main:refs/remotes/origin/main"])
            self.assertIn("http.followRedirects=false", call.args[0])
            self.assertEqual(call.kwargs["env"]["GIT_ALLOW_PROTOCOL"], "https")
            self.assertEqual(call.kwargs["env"]["GIT_TERMINAL_PROMPT"], "0")
            self.assertLessEqual(call.kwargs["timeout"], 15)
