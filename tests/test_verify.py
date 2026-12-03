import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify.py"


class VerifyTests(unittest.TestCase):
    def make_repository(self, root):
        files = {
            "skills/sample/SKILL.md": "---\nname: sample\ndescription: Use for a sample task.\n---\n",
            "CLAUDE.md": "@AGENTS.md\n",
            "AGENTS.md": "# Guide\n",
            ".release-please-manifest.json": "{}\n",
            ".claude-plugin/plugin.json": json.dumps({"version": "0.1.0"}),
        }
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        subprocess.run(["git", "init", "--quiet", str(root)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(root), "add", "."], check=True, capture_output=True)

    def run_verifier(self, root):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root)],
            capture_output=True, text=True, check=False,
        )

    def test_clean_repository_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repository(root)
            result = self.run_verifier(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(result.stdout.endswith("All checks passed\n"), result.stdout)
            self.assertIn("PASS Plugin version (skipped: manifest has no . key)", result.stdout)

    def test_private_content_fails_without_printing_private_word(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repository(root)
            private_word = "hidden" + "surname"
            (root / ".private-words").write_text("# ignored\n\n" + private_word + "\n", encoding="utf-8")
            content = "person" + "@" + "invalid.test\n" + "Z:" + "\\folder\\file\n" + private_word.upper() + "\n"
            (root / "content.txt").write_text(content, encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "content.txt"], check=True, capture_output=True)
            # A new file is checked before it is added.
            (root / "draft.md").write_text("person" + "@" + "invalid.test\n", encoding="utf-8")
            result = self.run_verifier(root)
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, 1, output)
            self.assertIn("FAIL Privacy", output)
            self.assertIn("content.txt:1: contains an email address", output)
            self.assertIn("content.txt:2: contains a Windows drive path", output)
            self.assertIn("content.txt:3: matches a private word", output)
            self.assertIn("draft.md:1: contains an email address", output)
            self.assertNotIn(".private-words", output)
            self.assertNotIn(private_word, output.lower())
            self.assertNotIn("All checks passed", output)


if __name__ == "__main__":
    unittest.main()
