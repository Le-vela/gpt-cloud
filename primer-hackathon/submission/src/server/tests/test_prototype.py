from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import unittest


PROTOTYPE = Path(__file__).resolve().parents[2] / "prototype" / "kavest-note.html"


class PrototypeTests(unittest.TestCase):
    def test_lens_note_and_record_structure_is_present(self) -> None:
        html = PROTOTYPE.read_text(encoding="utf-8")
        for marker in (
            'id="lensDetail" role="button"',
            'data-plugin-view="records"',
            'id="noteDialog"',
            'id="recordsSearch"',
            'fomo-shield-market-notes-v1',
        ):
            self.assertIn(marker, html)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for JavaScript syntax validation")
    def test_inline_javascript_has_no_syntax_error(self) -> None:
        html = PROTOTYPE.read_text(encoding="utf-8")
        scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, flags=re.DOTALL)
        self.assertTrue(scripts)
        for index, script in enumerate(scripts):
            result = subprocess.run(
                ["node", "--check", "-"],
                input=script,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, f"inline script {index}: {result.stderr}")


if __name__ == "__main__":
    unittest.main()
