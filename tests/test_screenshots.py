import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from test_emulator import Game


class ScreenshotTests(unittest.TestCase):
    def setUp(self):
        self.game = Game(render=True)
        self.addCleanup(self.game.close)

    def test_failure_saves_rendered_frame_and_preserves_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("test_emulator.SCREENSHOT_DIR", Path(tmp)):
                self.game.pyboy.tick(180, True, False)
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaisesRegex(AssertionError, "original failure"):
                        with self.game.screenshot_on_failure("gameplay"):
                            raise AssertionError("original failure")
            with Image.open(Path(tmp) / "gameplay.png") as image:
                self.assertEqual(image.size, (160, 144))
                self.assertGreater(len(image.getcolors(maxcolors=65536)), 1)

    def test_success_does_not_save_screenshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("test_emulator.SCREENSHOT_DIR", Path(tmp)):
                with self.game.screenshot_on_failure("gameplay"):
                    pass
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_screenshot_error_does_not_hide_original_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            not_directory = Path(tmp) / "file"
            not_directory.touch()
            error_output = io.StringIO()
            with patch("test_emulator.SCREENSHOT_DIR", not_directory):
                with contextlib.redirect_stderr(error_output):
                    with self.assertRaisesRegex(AssertionError, "original failure"):
                        with self.game.screenshot_on_failure("gameplay"):
                            raise AssertionError("original failure")
            self.assertIn("Could not save failure screenshot:", error_output.getvalue())


if __name__ == "__main__":
    unittest.main()