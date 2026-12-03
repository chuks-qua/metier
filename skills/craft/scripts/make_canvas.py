"""Make one canvas page that runs every candidate live, on a board to compare and in a list of their states.

Usage: python make_canvas.py .craft/<slug>/candidates [--out canvas.html] [--title "Home page"]

The page is `assets/canvas.html` with each candidate embedded whole, so it opens from disk or inline in a
chat without a server, and the user can drag, zoom, and click through every candidate in one place, and
choose any state of one as a picture in a list.
Run it again whenever a candidate changes: a canvas open from disk reloads itself, keeping the user's layout
and each candidate's screen. Once the user picks, run it with --picked so the canvas opens on that one.
Candidates switch screens through `?state=<name>` in their address, which an embedded page cannot change,
so every `location.search` and `location.href` in a candidate is routed through a small stand-in that asks
the canvas to reload that candidate in the new state.
"""
import argparse
import base64
import hashlib
import json
import mimetypes
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "canvas.html"
PLACEHOLDER = "__DATA__"
NAV = re.compile(r"\b(?:window\.|document\.)?location\.(search|href)\b")
# Only `?state=` and `&state=`, so script such as `model.state=name` is not taken for a screen.
STATE = re.compile(r"[?&]state=([A-Za-z0-9][\w-]*)")
# Comments are left out of the search for screens, so a note such as `/* entry: ?state=name */` is not one.
# A `//` right after a colon is part of an address such as https://, not a comment.
COMMENTS = re.compile(r"/\*.*?\*/|<!--.*?-->|(?:^|(?<=\s))//[^\n]*", re.S | re.M)
# Builders write the direction as `Direction: ...`, `Direction line: ...`, `**Direction:** ...`, or as a
# `## Direction` heading with the line under it.
DIRECTION = re.compile(r"\s*(?:#+\s*)?[*_]*Direction\b[^:]*:[*_]*\s*(.*)$")
DIRECTION_HEADING = re.compile(r"\s*#+\s*[*_]*Direction\W*$")
# A file name such as `a-calm.html` gives its own letter; any other name is lettered by its place.
LETTERED = re.compile(r"[A-Za-z]-")
SCREEN = re.compile(r"""\bdata-(?:go|state|step)=["']([\w -]+)["']""")
# A design with a play mode marks its play bar so, and plays at ?state=play; see references/play.md.
# Play has its own side of the canvas's switch, so it is never one of a design's states.
PLAY_BAR = re.compile(r"\bdata-craft-play\b")
PLAY_STATE = "play"
LOCAL_SRC = re.compile(r"""(\bsrc=["'])(?!https?:|data:|//|#)([^"']+)(["'])""")
LOCAL_URL = re.compile(r"""(url\(\s*["']?)(?!https?:|data:|//|#)([^"')]+?)(["']?\s*\))""")


def inline_local_files(html, folder):
    """Replace local image and font references with data URIs so the canvas needs no files beside it."""
    root = folder.resolve()

    def data_uri(match):
        path = (folder / match.group(2)).resolve()
        if not path.is_file() or root not in path.parents:
            print(f"warning: left {match.group(2)!r} as is; not a file inside {folder}", file=sys.stderr)
            return match.group(0)
        kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"{match.group(1)}data:{kind};base64,{encoded}{match.group(3)}"

    return LOCAL_URL.sub(data_uri, LOCAL_SRC.sub(data_uri, html))


def describe(md_path, stem):
    """Name, one-line direction and named states from the candidate's notes, falling back to the file name.

    Builders head their notes in different ways (`# Decisions: B, "On your side"`, `Direction: A, "Grown-up
    with money". Paddle's look...`), so the name is the first quoted phrase in a heading or direction line.
    """
    name, direction, states = re.sub(r"^[A-Za-z0-9]-", "", stem).replace("-", " ").capitalize(), "", []
    if not md_path.is_file():
        return name, direction, states
    lines = md_path.read_text(encoding="utf-8").splitlines()
    for line in lines[:6]:
        quoted = re.search(r'"([^"]+)"', line)
        if quoted and re.match(r"\s*(#|Direction\b)", line):
            name = quoted.group(1)
            break
    for i, line in enumerate(lines):
        inline = DIRECTION.match(line)
        if not direction and (inline or DIRECTION_HEADING.match(line)):
            direction = inline.group(1).strip() if inline else ""
            if not direction:
                # A heading on its own: the direction is the first line of text under it.
                below = next((rest.strip() for rest in lines[i + 1:] if rest.strip()), "")
                direction = "" if below.startswith("#") else below
            # Drop a leading `A, "Name".` that only repeats the label shown above it.
            direction = re.sub(r'^[A-Z],\s*"[^"]+"[.,]?\s*', "", direction)
        if re.match(r"\s*State list\b", line):
            states += STATE.findall(line)
    return name, direction, states


def load(folder):
    candidates = []
    pages = sorted(folder.glob("*.html"))
    # Own letters only when every file has one and no two share it, so two cards never show the same letter.
    own = [page.stem[0].upper() for page in pages if LETTERED.match(page.stem)]
    by_name = len(own) == len(pages) and len(set(own)) == len(own)
    for index, page in enumerate(pages):
        html = page.read_text(encoding="utf-8")
        name, direction, noted = describe(page.with_suffix(".md"), page.stem)
        if not direction:
            print(f"warning: {page.name} shows no direction line; start a line of its notes with 'Direction:'", file=sys.stderr)
        # Screens come from the notes' State list, then from ?state= links, then from the data-go /
        # data-state names that single-page candidates switch between.
        code = COMMENTS.sub(" ", html)
        marked = [n for group in SCREEN.findall(code) for n in group.split()]
        states = [s for s in dict.fromkeys(noted + STATE.findall(code) + marked) if s != PLAY_STATE]
        candidates.append({
            "id": page.stem,
            "letter": page.stem[0].upper() if by_name else chr(65 + index),
            "name": name,
            "direction": direction,
            "states": states,
            "plays": bool(PLAY_BAR.search(code)),
            "html": NAV.sub(r"__craft.\1", inline_local_files(html, page.parent)),
        })
    return candidates


def link_to(path, start):
    """The candidate's own file as a link relative to the canvas, or "" when no relative link reaches it."""
    try:
        return quote(Path(os.path.relpath(path.resolve(), start.resolve())).as_posix())
    except ValueError:  # on another drive, where only an absolute path would reach it
        return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("candidates", type=Path, help="folder holding the candidate .html files and their .md notes")
    parser.add_argument("--out", type=Path, help="where to write the canvas (default: canvas.html beside the folder)")
    parser.add_argument("--title", help="heading above the candidates (default: from the workspace name)")
    parser.add_argument("--picked", help="the candidate the user picked, by file name or letter; the canvas opens on it alone")
    args = parser.parse_args()

    if not args.candidates.is_dir():
        sys.exit(f"not a folder: {args.candidates}")
    candidates = load(args.candidates)
    if not candidates:
        sys.exit(f"no .html candidates in {args.candidates}")
    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count(PLACEHOLDER) != 1:
        sys.exit(f"{TEMPLATE} must hold {PLACEHOLDER} exactly once")
    title = args.title or args.candidates.resolve().parent.name.replace("-", " ").capitalize()
    # The browser files the user's layout under this name: the same candidates folder gets the same name
    # however often the canvas is rebuilt, and a hash keeps the folder's path out of the page.
    board = hashlib.sha256(str(args.candidates.resolve()).lower().encode("utf-8")).hexdigest()[:16]
    picked = ""
    if args.picked:
        wanted = args.picked.lower().removesuffix(".html")
        hits = [c["id"] for c in candidates if wanted in (c["id"].lower(), c["letter"].lower())]
        if len(hits) != 1:
            sys.exit(f"--picked {args.picked!r} names no single candidate; use one of: {', '.join(c['id'] for c in candidates)}")
        picked = hits[0]
    out = args.out or args.candidates.parent / "canvas.html"
    # Each card links to its candidate's own page, where tools that pick elements on a page can reach it;
    # inside the canvas it sits in a frame those tools do not look into.
    for c in candidates:
        c["file"] = link_to(args.candidates / f'{c["id"]}.html', out.parent)
    version_file = out.with_name(out.stem + "-version.js")
    data = {"title": title, "board": board, "picked": picked, "versionFile": version_file.name, "candidates": candidates}
    # The version changes whenever the page would, so an open canvas reloads only when there is something new.
    data["version"] = hashlib.sha256((template + json.dumps(data, sort_keys=True)).encode("utf-8")).hexdigest()[:16]
    # Escaping every "<" keeps candidate markup from ending the data block early; it stays valid JSON.
    page = template.replace(PLACEHOLDER, json.dumps(data).replace("<", "\\u003c"))
    out.write_text(page, encoding="utf-8")
    # Written after the page, so a canvas that sees the new version reloads into the new page.
    version_file.write_text(f'window.__craftVersion = "{data["version"]}";\n', encoding="utf-8")
    print(f"{out}: {len(candidates)} candidates ({', '.join(c['id'] for c in candidates)}), {len(page):,} characters")


if __name__ == "__main__":
    main()
