import json
import subprocess
import sys
import tempfile
import unittest
import shutil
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
            "tests/sample/__init__.py": "",
            "tests/test_repository.py": "",
        }
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        shutil.copytree(SCRIPT.parents[1] / "hooks" / "src", root / "hooks" / "src")
        shutil.copytree(SCRIPT.parents[1] / "hooks" / "bin", root / "hooks" / "bin")
        subprocess.run(["git", "init", "--quiet", str(root)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(root), "add", "."], check=True, capture_output=True)
        for path in (root / "hooks" / "bin").iterdir():
            if path.suffix not in {".exe", ".json"}:
                subprocess.run(["git", "-C", str(root), "update-index", "--chmod=+x", path.relative_to(root).as_posix()],
                               check=True, capture_output=True)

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

    def test_changed_hook_source_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repository(root)
            with (root / "hooks" / "src" / "main.go").open("a", encoding="utf-8") as source:
                source.write("\n// Changed source.\n")
            result = self.run_verifier(root)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("FAIL Hook programs", result.stdout)
            self.assertIn("source hash differs; run python scripts/build_hooks.py", result.stdout)

    def test_changed_hook_program_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repository(root)
            program = root / "hooks" / "bin" / "output-style-nudge-windows-amd64.exe"
            data = bytearray(program.read_bytes())
            data[-1] ^= 1
            program.write_bytes(data)
            result = self.run_verifier(root)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("FAIL Hook programs", result.stdout)
            self.assertIn("program hash differs or program missing; run python scripts/build_hooks.py", result.stdout)

    def test_test_folder_must_name_a_skill_and_be_found_by_unittest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repository(root)
            (root / "tests" / "orphan").mkdir()
            (root / "tests" / "orphan" / "test_orphan.py").write_text("", encoding="utf-8")
            result = self.run_verifier(root)
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, 1, output)
            self.assertIn("FAIL Test folders", output)
            self.assertIn("orphan:1: test folder must be named after a skill in skills/", output)
            self.assertIn("orphan:1: test folder needs an __init__.py so unittest finds it", output)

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
