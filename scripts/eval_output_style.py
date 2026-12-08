"""Replay a recorded conversation under an output style and count reply words.

Each run starts a fresh Claude Code session in a scratch directory that holds
only the style, sends the eval's user turns one at a time, and records how many
words each reply used against the turn's budget. The repository's plugin is
loaded too, so its output-style reminder hook runs as it would for a user.

    python scripts/eval_output_style.py output-styles/straight.md evals/straight/language-choice.json
"""

from __future__ import annotations

import argparse
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLE_NAME = "EvalStyle"


def word_count(text: str) -> int:
    return len(text.split())


def install_style(style: Path, workdir: Path) -> None:
    """Copy the style under a fixed name so it cannot clash with an installed one."""
    text = style.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise SystemExit(f"{style}: no frontmatter")
    renamed = [f"name: {STYLE_NAME}" if line.startswith("name:") else line for line in lines]
    target = workdir / ".claude" / "output-styles" / "eval-style.md"
    target.parent.mkdir(parents=True)
    target.write_text("\n".join(renamed) + "\n", encoding="utf-8")


def ask(workdir: Path, model: str, prompt: str, session: str | None) -> dict:
    claude = shutil.which("claude")
    if claude is None:
        raise SystemExit("claude is not on PATH")
    command = [
        claude, "-p", prompt,
        "--model", model,
        "--output-format", "json",
        # Project settings only: the user's own plugins and hooks would skew the count.
        "--setting-sources", "project",
        "--settings", json.dumps({"outputStyle": STYLE_NAME}),
        "--plugin-dir", str(ROOT),
        # No tools, so each reply is the model's answer and not a tool transcript.
        "--tools", "",
    ]
    if session:
        command += ["--resume", session]
    done = subprocess.run(command, cwd=workdir, capture_output=True, text=True, encoding="utf-8", timeout=300)
    if done.returncode != 0:
        raise RuntimeError(f"claude exited {done.returncode}: {done.stderr.strip() or done.stdout.strip()}")
    events = json.loads(done.stdout)
    # Newer CLIs print a list of events; the last "result" event holds the reply.
    if isinstance(events, list):
        result = next(event for event in reversed(events) if event.get("type") == "result")
    else:
        result = events
    if result.get("is_error"):
        raise RuntimeError(f"claude reported an error: {result.get('result')}")
    return result


def run_once(style: Path, turns: list[dict], model: str) -> list[str]:
    with tempfile.TemporaryDirectory(prefix="style-eval-") as scratch:
        workdir = Path(scratch)
        install_style(style, workdir)
        session = None
        replies = []
        for turn in turns:
            result = ask(workdir, model, turn["user"], session)
            session = result["session_id"]
            replies.append(result["result"])
        return replies


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("style", type=Path, help="output style file to test")
    parser.add_argument("eval", type=Path, help="eval JSON with the user turns and word budgets")
    parser.add_argument("--runs", type=int, default=2, help="independent replays, run in parallel")
    parser.add_argument("--model", default="opus")
    parser.add_argument("--save", type=Path, help="write every reply to this JSON file")
    args = parser.parse_args()

    spec = json.loads(args.eval.read_text(encoding="utf-8"))
    turns = spec["turns"]
    default_budget = spec["budget_words"]
    with ThreadPoolExecutor(max_workers=args.runs) as pool:
        runs = list(pool.map(lambda _: run_once(args.style, turns, args.model), range(args.runs)))

    print(f"{spec['name']}: {args.style}, {args.runs} runs, model {args.model}")
    print(f"{'turn':>4} {'budget':>6} {'before':>6}  words per run")
    over = 0
    totals = [0] * args.runs
    for index, turn in enumerate(turns):
        budget = turn.get("budget_words", default_budget)
        counts = [word_count(replies[index]) for replies in runs]
        totals = [total + count for total, count in zip(totals, counts)]
        flag = ""
        if statistics.median(counts) > budget:
            over += 1
            flag = "  over"
        before = turn.get("reference_words", "")
        print(f"{index:>4} {budget:>6} {before:>6}  {' / '.join(map(str, counts))}{flag}")
    print(f"total words per run: {' / '.join(map(str, totals))}")
    print(f"turns over budget (median of runs): {over} of {len(turns)}")

    if args.save:
        args.save.write_text(json.dumps({"style": str(args.style), "runs": runs}, indent=2), encoding="utf-8")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
