"""v5.7.6: the Git Bash, Cygwin and WSL spellings of a drive are judged like the Windows spelling."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "hooks"))
import guard  # noqa: E402


@unittest.skipUnless(os.name == "nt", "drive spellings are a Windows matter")
class PosixDriveTests(unittest.TestCase):
    def setUp(self):
        home = os.path.expanduser("~").replace("\\", "/")
        self.letter, self.rest = home[0].lower(), home[2:]
        self.project = home[:2] + "/Projects/demo"

    def test_blocked(self):
        d, rest = self.letter, self.rest
        for cmd in [
            f"grep -r x /{d}{rest}",
            f"grep -r x /mnt/{d}{rest}",
            f"grep -r x /cygdrive/{d}{rest}",
            f"cd /{d}{rest} && grep -r x .",
            f"cat /{d}{rest}/.claude/agents/*",
            f"grep -r x /{d}",
            f"find /{d}/ -name x",
            f"cd /{d} && grep -r x .",
        ]:
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(guard.check_command(cmd, self.project))

    def test_allowed(self):
        d, rest = self.letter, self.rest
        for cmd in [
            f"grep -r x /{d}{rest}/Projects/demo/src",
            f"cd /{d}{rest}/Projects/demo && grep -r x src",
            f"cmd /{d} dir /s",
            f"findstr /s /{d}:x *.txt",
        ]:
            with self.subTest(cmd=cmd):
                self.assertIsNone(guard.check_command(cmd, self.project))


if __name__ == "__main__":
    unittest.main()
