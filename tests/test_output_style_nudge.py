import json
import os
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HOOK = ["sh", str(ROOT / "hooks" / "run.sh"), "output-style-nudge"]


def prompt(text: str) -> dict:
    return {"type": "user", "message": {"role": "user", "content": text}}


def reply(words: int) -> dict:
    return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "word " * words}]}}


def tool_result() -> dict:
    return {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}}


def write_style(styles: pathlib.Path, file: str, frontmatter: str) -> None:
    styles.mkdir(parents=True, exist_ok=True)
    (styles / file).write_text(f"---\n{frontmatter}\n---\n\nBody.\n", encoding="utf-8")


class OutputStyleNudgeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.home = pathlib.Path(self.dir.name)
        self.styles = self.home / ".claude" / "output-styles"
        self.styles.mkdir(parents=True)
        self.set_style("metier:Straight")

    def tearDown(self) -> None:
        self.dir.cleanup()

    def set_style(self, style: str, settings: pathlib.Path | None = None) -> None:
        settings = settings or self.home / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(json.dumps({"outputStyle": style}), encoding="utf-8")

    def run_hook(self, rows: list[dict], cwd: str = "", command: list[str] | None = None) -> str | None:
        transcript = self.home / "transcript.jsonl"
        transcript.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        payload = {"hook_event_name": "UserPromptSubmit", "transcript_path": str(transcript), "cwd": cwd, "prompt": "next"}
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home), "CLAUDE_PLUGIN_ROOT": str(ROOT)}
        proc = subprocess.run(command or HOOK, input=json.dumps(payload), capture_output=True,
                              text=True, check=True, env=env)
        return json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"] if proc.stdout else None

    def test_plugin_registers_the_hook_and_its_launcher_runs_it(self) -> None:
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        command = hooks["UserPromptSubmit"][0]["hooks"][0]["command"]
        self.assertEqual(command, 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/run.sh" output-style-nudge')
        self.assertIn("output style is Straight", self.run_hook([prompt("a")]))

    def test_straight_reminds_on_the_first_message_and_after_a_long_reply(self) -> None:
        first = self.run_hook([prompt("rust or go?")])
        self.assertIn("Answer the question asked, not the next one", first)
        self.assertIsNotNone(self.run_hook([prompt("a"), reply(80), tool_result(), reply(80), prompt("next")]))
        self.assertIsNone(self.run_hook([prompt("a"), reply(500), prompt("b"), reply(100)]))

    def test_a_users_own_style_with_a_nudge_gets_its_own_reminder(self) -> None:
        write_style(self.styles, "terse.md", 'name: Terse\nnudge: "Keep it terse."\nnudge-after-words: 50')
        self.set_style("Terse")
        self.assertIn("output style is Terse", self.run_hook([prompt("a"), reply(60)]))
        self.assertIsNone(self.run_hook([prompt("a"), reply(40)]))
        write_style(self.styles, "terse.md", "name: Terse\nnudge: Keep it terse.")
        self.assertIn("Keep it terse.", self.run_hook([prompt("a")]))
        self.assertIsNone(self.run_hook([prompt("a"), reply(500)]))

    def test_silent_for_styles_it_cannot_read_or_without_a_nudge(self) -> None:
        write_style(self.styles, "chatty.md", "name: Chatty")
        for style in ("Chatty", "Explanatory", "other-plugin:Straight"):
            self.set_style(style)
            self.assertIsNone(self.run_hook([prompt("a")]), style)

    def test_project_settings_and_styles_win_over_the_users(self) -> None:
        write_style(self.styles, "terse.md", 'name: Terse\nnudge: "User rule."')
        project = self.home / "project"
        write_style(project / ".claude" / "output-styles", "terse.md", 'name: Terse\nnudge: "Project rule."')
        self.set_style("Terse", project / ".claude" / "settings.json")
        self.assertIn("Project rule.", self.run_hook([prompt("a")], cwd=str(project)))
        self.set_style("Explanatory", project / ".claude" / "settings.local.json")
        self.assertIsNone(self.run_hook([prompt("a")], cwd=str(project)))


if __name__ == "__main__":
    unittest.main()
