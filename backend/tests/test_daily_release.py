import importlib.util
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).parents[2] / ".github" / "scripts" / "daily_release.py"
SPEC = importlib.util.spec_from_file_location("daily_release", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
daily_release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(daily_release)


class DailyReleaseTests(unittest.TestCase):
    def test_release_day_uses_tag_time_when_tag_is_not_on_main(self):
        day = daily_release.dt.date(2026, 12, 2)
        window = (
            "feat: recover releases<<BODY>><<END>>"
            "feat: recover releases<<BODY>><<END>>"
        )
        commands = []

        def fake_git(*args):
            commands.append(args)
            if args[:2] == ("rev-list", "-1"):
                return "target"
            if args[:2] == ("rev-list", "-n"):
                return "previous"
            if args[:2] == ("log", "-1"):
                return "2026-12-01T19:04:07+08:00"
            if args[0] == "log":
                return window
            if args[0] == "tag":
                return ""
            raise AssertionError(f"Unexpected git command: {args}")

        output = io.StringIO()
        with (
            patch.object(daily_release, "git", side_effect=fake_git),
            patch.object(daily_release, "is_ancestor", return_value=False),
            redirect_stdout(output),
        ):
            released = daily_release.release_day(
                day, "v2.0.5", (2, 0, 5), "auto", "leshvinsk/free-stop", True
            )

        self.assertEqual(released, ("v2.1.0", (2, 1, 0)))
        self.assertEqual(len(daily_release.parse_commits(window)), 1)
        self.assertTrue(
            any(
                command[0] == "log"
                and "--since=2026-12-01T19:04:07+08:00" in command
                and command[-1] == "target"
                for command in commands
            )
        )
        self.assertIn("Free Stop v2.1.0", output.getvalue())


if __name__ == "__main__":
    unittest.main()
