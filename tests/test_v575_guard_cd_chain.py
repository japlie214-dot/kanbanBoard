"""v5.7.5: 'cd' is followed in order, and an exponent is not a wildcard."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "hooks"))
import guard  # noqa: E402

HOME = os.path.expanduser("~").replace("\\", "/")
PROJECT = HOME[:2] + "/Projects/demo/web" if HOME[1:2] == ":" else "/srv/demo/web"


class CdChainAndPowerTests(unittest.TestCase):
    def test_allowed(self):
        for cmd, cwd in [
            ("cd src/features/prism && python - <<'EOF'\ny = (x - m) ** 2\nEOF\ncd ../../.. && npm test", PROJECT),
            ("cd a/b/c; cd ../../..; ls *.md", PROJECT),
            ("python -c \"print(2 ** 10)\"", HOME),
        ]:
            with self.subTest(cmd=cmd):
                self.assertIsNone(guard.check_command(cmd, cwd))

    def test_blocked(self):
        for cmd, cwd in [
            ("cd .claude && cd agents && cat *.md", HOME),
            ("cd " + HOME + "/x/y && cd ../.. && cat .claude/agents/*", PROJECT),
            ("(cd a/b); cd ..; cat */.claude/agents/*", HOME),
            ("cat **", HOME),
        ]:
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(guard.check_command(cmd, cwd))


if __name__ == "__main__":
    unittest.main()
