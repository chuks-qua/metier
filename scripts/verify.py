"""Check skills, repository links, plugin versions and public text."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

from build_hooks import PROGRAMS, source_hash


EMAIL = re.compile(r"[\w.!#$%&'*+/=?^`{|}~-]+@[\w-]+(?:\.[\w-]+)+")
DRIVE_PATH = re.compile(r"\b[A-Za-z]:[/\\][A-Za-z0-9]")
HOME_PATH = re.compile(r"/(?:Users|home)/[^\s/]+")
MARKDOWN_LINK = re.compile(r"!?\[[^\]\n]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)")
LINK_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(<[^>]+>|\S+)", re.MULTILINE)


def frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return {}
    try:
        end = lines.index("---", 1)
    except ValueError:
        return {}
    fields = {}
    for index, line in enumerate(lines[1:end], 1):
        match = re.match(r"^(name|description):\s*(.*)$", line)
        if not match:
            continue
        key, value = match.groups()
        if value in {"|", ">", "|-", ">-", "|+", ">+"}:
            following = []
            for continuation in lines[index + 1:end]:
                if continuation and not continuation[0].isspace():
                    break
                following.append(continuation.strip())
            value = " ".join(following)
        elif value.startswith('"'):
            try:
                value = json.loads(value)
            except ValueError:
                value = ""
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1].replace("''", "'")
        else:
            value = re.split(r"\s+#", value, maxsplit=1)[0]
            if value in {"null", "~"}:
                value = ""
        fields[key] = value
    return fields


def verify(root):
    failures = []

    def fail(path, line, reason):
        failures.append((str(path), line, reason))

    def result(label, start, note=""):
        status = "FAIL" if len(failures) > start else "PASS"
        print(f"{status} {label}{note}")

    # Untracked files count too, so a local run catches a new file before `git add`.
    tracked = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."],
        capture_output=True, check=False,
    )
    if tracked.returncode:
        print("FAIL Tracked files")
        print(".:1: git ls-files failed")
        return 1
    paths = [Path(name) for name in tracked.stdout.decode("utf-8").split("\0") if name]
    texts = {}
    for path in paths:
        if path == Path(".private-words"):
            # The list itself names every private word, and never belongs in the repository.
            continue
        target = root / path
        if not target.resolve().is_relative_to(root):
            fail(path, 1, "tracked path leaves the root")
            continue
        try:
            texts[path] = target.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        except OSError:
            fail(path, 1, "cannot read tracked file")

    start = len(failures)
    skills = root / "skills"
    if not skills.is_dir():
        fail("skills", 1, "missing skills folder")
    else:
        for folder in sorted(skills.iterdir()):
            if not folder.is_dir():
                continue
            skill = folder / "SKILL.md"
            path = skill.relative_to(root)
            try:
                fields = frontmatter(skill.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                fail(path, 1, "missing or unreadable SKILL.md")
                continue
            if fields.get("name") != folder.name:
                fail(path, 1, "frontmatter name must equal the folder name")
            description = fields.get("description")
            if not isinstance(description, str) or not description.strip():
                fail(path, 1, "frontmatter description must be non-empty")
    result("Skills", start)

    # tests/<skill>/ holds one skill's tests; tests for the whole repository sit in tests/ itself.
    start = len(failures)
    tests = root / "tests"
    if tests.is_dir():
        for folder in sorted(tests.iterdir()):
            if not folder.is_dir() or folder.name == "__pycache__":
                continue
            path = folder.relative_to(root)
            if not (skills / folder.name).is_dir():
                fail(path, 1, "test folder must be named after a skill in skills/")
            # Without __init__.py, unittest discovery skips the folder without a word.
            if not (folder / "__init__.py").is_file():
                fail(path, 1, "test folder needs an __init__.py so unittest finds it")
    result("Test folders", start)

    start = len(failures)
    try:
        entry = (root / "CLAUDE.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        entry = ""
    if entry not in {"@AGENTS.md", "@AGENTS.md\n"}:
        fail("CLAUDE.md", 1, "must hold exactly @AGENTS.md")
    result("Claude entry", start)

    start = len(failures)
    for path, text in texts.items():
        if path.suffix.lower() != ".md":
            continue
        # Code examples are not Markdown links.
        visible = re.sub(r"(```|~~~)[^\n]*\n[\s\S]*?\1", lambda m: "\n" * m[0].count("\n"), text)
        visible = re.sub(r"`[^`\n]+`", lambda m: " " * len(m[0]), visible)
        matches = list(MARKDOWN_LINK.finditer(visible)) + list(LINK_DEFINITION.finditer(visible))
        for match in matches:
            link = match[1].strip("<>")
            if link.lower().startswith(("http:", "https:", "mailto:", "#")):
                continue
            link = unquote(link.split("#", 1)[0])
            target = (root / path.parent / link).resolve()
            line = visible.count("\n", 0, match.start()) + 1
            if not target.is_relative_to(root):
                fail(path, line, "link leaves the root")
            elif not target.exists():
                fail(path, line, "link target does not exist")
    result("Links", start)

    start = len(failures)
    note = ""
    try:
        manifest = json.loads((root / ".release-please-manifest.json").read_text(encoding="utf-8"))
        if "." not in manifest:
            note = " (skipped: manifest has no . key)"
        else:
            plugin = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
            if plugin.get("version") != manifest["."]:
                fail(".claude-plugin/plugin.json", 1, "version differs from the manifest")
    except (OSError, ValueError, TypeError, AttributeError):
        fail(".release-please-manifest.json", 1, "cannot compare release and plugin versions")
    result("Plugin version", start, note)

    start = len(failures)
    rebuild = "run python scripts/build_hooks.py"
    try:
        source = root / "hooks" / "src"
        programs = root / "hooks" / "bin"
        manifest = json.loads((programs / "build.json").read_text(encoding="utf-8"))
        if manifest["source_sha256"] != source_hash(source):
            fail("hooks/src", 1, f"source hash differs; {rebuild}")
        toolchain = re.search(r"^toolchain (\S+)$", (source / "go.mod").read_text(encoding="utf-8"), re.MULTILINE)
        if not toolchain or manifest["go_version"] != toolchain[1]:
            fail("hooks/bin/build.json", 1, f"Go version differs; {rebuild}")
        if set(manifest["programs"]) != set(PROGRAMS):
            fail("hooks/bin/build.json", 1, f"program list differs; {rebuild}")
        for name in PROGRAMS:
            path = programs / name
            if not path.is_file() or manifest["programs"].get(name) != hashlib.sha256(path.read_bytes()).hexdigest():
                fail(f"hooks/bin/{name}", 1, f"program hash differs or program missing; {rebuild}")
        for path in programs.iterdir():
            if path.name not in {*PROGRAMS, "build.json"}:
                fail(path.relative_to(root), 1, f"extra program; {rebuild}")
    except (OSError, ValueError, KeyError, TypeError):
        fail("hooks/bin/build.json", 1, f"cannot verify hook programs; {rebuild}")
    modes = subprocess.run(["git", "-C", str(root), "ls-files", "-s", "hooks/bin"],
                           capture_output=True, text=True, check=False)
    if modes.returncode:
        fail("hooks/bin", 1, "git ls-files -s failed")
    for entry in modes.stdout.splitlines():
        metadata, path = entry.split("\t", 1)
        if path.rsplit("/", 1)[-1] in PROGRAMS and not path.endswith(".exe") and metadata.split()[0] != "100755":
            fail(path, 1, f"program must be executable; git update-index --chmod=+x {path}")
    result("Hook programs", start)

    start = len(failures)
    private_file = root / ".private-words"
    private_words = []
    if private_file.exists():
        private_words = [
            re.compile(r"(?<!\w)" + re.escape(word.strip()) + r"(?!\w)", re.IGNORECASE)
            for word in private_file.read_text(encoding="utf-8").splitlines()
            if word.strip() and not word.strip().startswith("#")
        ]
    for path, text in texts.items():
        for line, content in enumerate(text.splitlines(), 1):
            for match in EMAIL.finditer(content):
                address = match[0].lower()
                domain = address.rsplit("@", 1)[1]
                if domain not in {"users.noreply.github.com", "example.com", "example.org"}:
                    fail(path, line, "contains an email address")
            if DRIVE_PATH.search(content):
                fail(path, line, "contains a Windows drive path")
            if HOME_PATH.search(content):
                fail(path, line, "contains a home folder path")
            if any(pattern.search(content) for pattern in private_words):
                fail(path, line, "matches a private word")
    result("Privacy", start)

    for path, line, reason in failures:
        print(f"{path}:{line}: {reason}")
    if failures:
        return 1
    print("All checks passed")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    raise SystemExit(verify(args.root.resolve()))
