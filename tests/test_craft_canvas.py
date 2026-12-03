from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "craft" / "scripts" / "make_canvas.py"
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000100e221bc330000000049454e44ae426082"
)

# Reads its screen from the address: a plain link and a script both change it.
PLAIN = """<!doctype html><html><head><meta charset=utf-8></head><body>
<h1 id=screen></h1><a id=next href="?state=next">Next</a><button id=set>Set</button>
<script>
document.getElementById('screen').textContent = new URLSearchParams(location.search).get('state') || 'start';
document.getElementById('set').onclick = function(){ location.search = '?state=set'; };
</script></body></html>"""

# Switches screens in place and records each one with history.pushState, as single-page candidates do.
PUSHY = """<!doctype html><html><head><meta charset=utf-8></head><body>
<h1 id=screen>start</h1><button id=push>Push</button>
<script>
window.loadedOnce = true;
document.getElementById('push').onclick = function(){
  history.pushState(null, '', location.pathname + '?state=pushed');
  document.getElementById('screen').textContent = 'pushed';
};
</script></body></html>"""


# Reads and records its screen through the whole address, as some builders write it.
WHOLE = """<!doctype html><html><head><meta charset=utf-8></head><body>
<h1 id=screen></h1><button id=move>Move</button>
<script>
document.getElementById('screen').textContent = new URL(location.href).searchParams.get('state') || 'start';
document.getElementById('move').onclick = function(){
  var u = new URL(location.href); u.searchParams.set('state', 'moved'); history.replaceState(null, '', u);
  document.getElementById('screen').textContent = 'moved';
};
</script></body></html>"""

# Switches screens with its own buttons and never looks at its address, so the canvas cannot reach them.
DEAF = """<!doctype html><html><head><meta charset=utf-8></head><body>
<h1 id=screen>start</h1><button data-go="locked">Locked</button>
</body></html>"""


# A play mode that offers window.craftPlay, as references/play.md describes. It records each call in #log and
# keeps a status of its own, so the canvas's bar and step list can be checked against what the page says.
PLAYER = """<!doctype html><html><head><meta charset=utf-8></head><body>
<h1 id=screen></h1><p id=log></p>
<nav id=bar data-craft-play>The page's own bar</nav>
<script>
var where = new URLSearchParams(location.search).get('state') || 'start';
document.getElementById('screen').textContent = where;
var PATHS = [
  {id: 'main', name: 'Sign in', steps: ['Type the email', 'Type a password', 'Press Continue', 'Type the code']},
  {id: 'wrong', name: 'Wrong password', steps: ['Type the email', 'Type a wrong password', 'Press Continue']}
];
var now = {path: null, step: 0, total: 0, playing: false, ended: false, reduced: false}, listeners = [];
function tell(text){
  document.getElementById('log').textContent = text;
  listeners.forEach(function(f){ f(JSON.parse(JSON.stringify(now))); });
}
function reach(n){ now.step = n; now.ended = n === now.total; if (now.ended) now.playing = false; }
if (where === 'play') window.craftPlay = {
  paths: PATHS,
  start: function(id){
    now.path = id; now.total = PATHS.filter(function(p){ return p.id === id; })[0].steps.length;
    now.playing = true; reach(1); tell('start ' + id);
  },
  pause: function(){ now.playing = false; tell('pause'); },
  resume: function(){ now.playing = true; tell('resume'); },
  next: function(){ reach(Math.min(now.total, now.step + 1)); tell('next'); },
  jump: function(n){ reach(n); now.playing = false; tell('jump ' + n); },
  restart: function(){ now.playing = true; reach(1); tell('restart'); },
  reduced: function(on){ now.reduced = !!on; tell('reduced ' + !!on); },
  listen: function(fn){ listeners.push(fn); fn(JSON.parse(JSON.stringify(now))); }
};
</script></body></html>"""

# Links and forms that lead back to the page itself, which an embedded page resolves against the canvas's address.
HOMING = """<!doctype html><html><head><meta charset=utf-8></head><body style="height:3000px">
<h1 id=screen></h1><a id=to-terms href="#terms">Terms</a><a id=same href="">Same</a>
<form id=ask><input name=state value=sent><button>Ask</button></form>
<form action="#" method=post><button id=send>Send</button></form>
<p id=terms style="margin-top:2000px">Terms</p>
<script>
document.getElementById('screen').textContent = new URLSearchParams(location.search).get('state') || 'start';
addEventListener('hashchange', function(){ document.body.dataset.hash = location.hash; });
</script></body></html>"""

# Shows its screen from the address and nothing else.
READS = """<!doctype html><html><head><meta charset=utf-8></head><body><h1 id=screen></h1>
<script>document.getElementById('screen').textContent = new URLSearchParams(location.search).get('state') || 'start';</script>
</body></html>"""

# Marks a play bar but offers nothing the canvas can work.
BARE_PLAYER = """<!doctype html><html><head><meta charset=utf-8></head><body>
<h1 id=screen></h1><nav data-craft-play><button data-path="main">Sign in</button></nav>
<script>document.getElementById('screen').textContent = new URLSearchParams(location.search).get('state') || 'start';</script>
</body></html>"""


class CanvasTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name) / "home-page"
        self.candidates = self.workspace / "candidates"
        self.candidates.mkdir(parents=True)

    def make(self, *options: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.candidates), *options],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def data(self) -> dict:
        canvas = (self.workspace / "canvas.html").read_text(encoding="utf-8")
        block = re.search(r'<script type="application/json" id="craft-data">(.*?)</script>', canvas, re.S)
        return json.loads(block.group(1))

    def write(self, name: str, html: str, notes: str = "") -> None:
        (self.candidates / f"{name}.html").write_text(html, encoding="utf-8")
        if notes:
            (self.candidates / f"{name}.md").write_text(notes, encoding="utf-8")

    def open_canvas(self, playwright, errors: list[str], width: int = 1500, height: int = 900):
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((self.workspace / "canvas.html").as_uri())
        return browser, page

    def test_canvas_embeds_each_candidate_whole_and_safely(self) -> None:
        (self.candidates / "pic.png").write_bytes(PNG)
        (self.workspace / "outside.png").write_bytes(PNG)
        first = (
            "<!doctype html><title>One</title><img src=\"pic.png\"><img src=\"../outside.png\">"
            "<a href=\"?state=detail\">Detail</a>"
            "<script>var s = new URLSearchParams(location.search); var t = '</script>';</script>"
        )
        self.write(
            "a-first",
            first,
            '# Decisions: A, "First idea"\n\nDirection: A, "First idea". Plain and quiet.\n\n'
            "State list: default, `?state=detail`, `?state=empty`.\n",
        )
        self.write("b-second", "<!doctype html><p>Two</p>")
        # A state list that names play, and a marked bar: play is a side of the design, never one of its states.
        self.write(
            "c-third",
            "<!doctype html><nav data-craft-play></nav><a href=\"?state=play\">Play</a><a href=\"?state=help\">Help</a>",
            "Direction: plays.\n\nState list: ?state=play ?state=help\n",
        )

        result = self.make()

        data = self.data()
        self.assertEqual(data["title"], "Home page")
        # The version file an open canvas watches holds the version of the page just written.
        self.assertIn(data["version"], (self.workspace / "canvas-version.js").read_text(encoding="utf-8"))
        self.assertEqual(data["picked"], "")
        first, second, third = data["candidates"]
        self.assertEqual((first["letter"], first["name"], first["direction"]), ("A", "First idea", "Plain and quiet."))
        self.assertEqual(first["states"], ["detail", "empty"])
        self.assertEqual((second["letter"], second["name"], second["direction"]), ("B", "Second", ""))
        self.assertEqual(first["file"], "candidates/a-first.html")
        # The mark alone sets plays, whatever the state list says.
        self.assertEqual([c["plays"] for c in data["candidates"]], [False, False, True])
        self.assertEqual(third["states"], ["help"])
        # The candidate's own closing-script text survives inside the data block instead of ending it.
        self.assertIn("var t = '</script>'", first["html"])
        self.assertIn("new URLSearchParams(__craft.search)", first["html"])
        self.assertNotIn("location.search", first["html"])
        self.assertIn('src="data:image/png;base64,', first["html"])
        # A file outside the candidates folder is never read into the page.
        self.assertIn('src="../outside.png"', first["html"])
        self.assertIn("outside.png", result.stderr)

        # The pick can be named by letter; a name that fits no candidate stops with the names that do.
        self.make("--picked", "B")
        self.assertEqual(self.data()["picked"], "b-second")
        wrong = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.candidates), "--picked", "z"],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        self.assertNotEqual(wrong.returncode, 0)
        self.assertIn("a-first, b-second, c-third", wrong.stderr)

    def test_cards_read_names_and_notes_as_builders_write_them(self) -> None:
        # No letter prefixes, and two names that start with F.
        self.write("familiar", "<!doctype html><p>One</p>", "# Familiar\n\n## Direction\n\nPlain blue single column.\n")
        self.write("focused", "<!doctype html><p>Two</p>", "**Direction:** Warm paper beside a green panel.\n")
        self.write(
            "quiet-split",
            "<!doctype html><a href=\"?state=locked\">Locked</a>"
            "<script>/* entry: ?state=name */ // or ?state=other\n"
            "var model = {}; var name = 'x'; model.state=name;</script>",
        )

        result = self.make()

        familiar, focused, quiet = self.data()["candidates"]
        self.assertEqual([c["letter"] for c in (familiar, focused, quiet)], ["A", "B", "C"])
        self.assertEqual(quiet["name"], "Quiet split")
        self.assertEqual(familiar["direction"], "Plain blue single column.")
        self.assertEqual(focused["direction"], "Warm paper beside a green panel.")
        # Neither a comment nor a script assignment is a screen.
        self.assertEqual(quiet["states"], ["locked"])
        self.assertIn("quiet-split.html shows no direction line", result.stderr)
        self.assertNotIn("familiar.html shows no direction", result.stderr)

    def test_every_design_is_listed_until_a_pick_and_the_others_come_back_on_request(self) -> None:
        for letter, name in (("a", "first"), ("b", "second"), ("c", "third")):
            self.write(f"{letter}-{name}", PLAIN, f"Direction: the {name} idea.\n\nState list: ?state=locked\n")
        self.make("--title", "Test")
        errors: list[str] = []

        with sync_playwright() as playwright:
            browser, page = self.open_canvas(playwright, errors)
            rows, cards = page.locator(".dsg:visible"), page.locator(".card")
            # Before a pick: every design is listed and on the board, and nothing offers to hide the others.
            everyone = [re.compile(r"A\s*First"), re.compile(r"B\s*Second"), re.compile(r"C\s*Third")]
            expect(rows).to_have_text(everyone)
            expect(page.get_by_role("button", name="All designs")).to_have_attribute("aria-current", "true")
            expect(page.get_by_role("button", name=re.compile("other designs"))).to_have_count(0)
            expect(cards).to_have_count(3)
            for index in range(3):
                expect(cards.nth(index)).to_have_css("visibility", "visible")
                expect(cards.nth(index).locator(".name")).to_have_text(["First", "Second", "Third"][index])
            expect(page.locator("#mdir")).to_be_hidden()

            # After a pick: only the pick is listed, with the one way back to the others.
            self.make("--picked", "b")
            expect(rows).to_have_text([re.compile(r"B\s*Second")])
            expect(page.get_by_role("button", name="Show other designs")).to_be_visible()
            expect(page.get_by_role("button", name="All designs")).to_be_hidden()
            expect(cards.nth(1)).to_have_css("visibility", "visible")
            expect(cards.nth(0)).to_have_css("visibility", "hidden")
            expect(page.locator("#mdir")).to_have_text("the second idea.")

            # The pick moves to another state; hiding the others again returns to it, where it was left.
            page.get_by_role("button", name="Locked", exact=True).click()
            frame = page.frame_locator(".card:nth-of-type(2) iframe")
            expect(frame.locator("#screen")).to_have_text("locked")
            page.get_by_role("button", name="Show other designs").click()
            expect(rows).to_have_text(everyone)
            expect(page.get_by_role("button", name="All designs")).to_have_attribute("aria-current", "true")
            for index in range(3):
                expect(cards.nth(index)).to_have_css("visibility", "visible")
            page.get_by_role("button", name="Hide other designs").click()
            expect(rows).to_have_text([re.compile(r"B\s*Second")])
            expect(cards.nth(0)).to_have_css("visibility", "hidden")
            expect(page.get_by_role("button", name="Locked", exact=True)).to_have_attribute("aria-current", "true")
            expect(frame.locator("#screen")).to_have_text("locked")
            # The frame is sized after the direction line is back, so it still fits above the bottom edge.
            fits = "() => { const f = document.querySelector('.card:not(.away) .frame').getBoundingClientRect(); return f.bottom <= document.getElementById('view').getBoundingClientRect().bottom; }"
            self.assertTrue(page.evaluate(fits))
            browser.close()

        self.assertEqual(errors, [])

    def test_states_are_listed_by_name_each_shows_large_and_all_states_shows_every_frame(self) -> None:
        self.write("a-plain", PLAIN, "Direction: reads its address.\n\nState list: ?state=password-error ?state=play\n")
        self.make()
        errors: list[str] = []

        with sync_playwright() as playwright:
            browser, page = self.open_canvas(playwright, errors)
            page.locator(".dsg").click()
            names = page.locator(".th")
            # Named from the ids, the page with no ?state= first, and play never one of them: it has no side here.
            expect(names).to_have_text(["First state", "Password error", "Next", "Set"])
            expect(page.get_by_role("button", name="Play", exact=True)).to_have_count(0)
            expect(page.get_by_role("button", name="First state")).to_have_attribute("aria-current", "true")

            frame = page.frame_locator(".card iframe")
            names.nth(1).click()
            expect(frame.locator("#screen")).to_have_text("password-error")
            expect(page.locator("#crumb")).to_have_text("A · Plain › Password error")
            expect(names.nth(1)).to_have_attribute("aria-current", "true")
            # Large: the frame fills the main area's width rather than sitting at board size.
            self.assertGreater(page.locator(".card .frame").bounding_box()["width"], 700)

            # Every state as a labelled, live frame; the picture is not a page to click about in.
            page.get_by_role("button", name="All states").click()
            tiles = page.locator(".tile")
            expect(tiles.locator(".cap")).to_have_text(["First state", "Password error", "Next", "Set"])
            expect(tiles.nth(2).frame_locator("iframe").locator("#screen")).to_have_text("next")
            expect(page.locator("#crumb")).to_have_text("A · Plain › All states")
            self.assertEqual(tiles.first.locator("iframe").evaluate("f => getComputedStyle(f).pointerEvents"), "none")
            self.assertTrue(tiles.first.locator("iframe").evaluate("f => f.inert && f.tabIndex === -1"))
            tiles.nth(3).click()
            expect(frame.locator("#screen")).to_have_text("set")
            expect(page.locator("#crumb")).to_have_text("A · Plain › Set")
            browser.close()

        self.assertEqual(errors, [])

    def test_pictures_load_only_when_scrolled_into_view(self) -> None:
        many = " ".join(f"?state=s{n:02d}" for n in range(1, 41))
        self.write("a-many", READS, f"Direction: many states.\n\nState list: {many}\n")
        self.make()
        errors: list[str] = []

        with sync_playwright() as playwright:
            browser, page = self.open_canvas(playwright, errors)
            page.locator(".dsg").click()
            thumbs = page.locator(".th iframe")
            expect(thumbs).to_have_count(41)
            expect(thumbs.first).to_have_attribute("srcdoc", re.compile("craftNav"))
            self.assertIsNone(thumbs.last.get_attribute("srcdoc"))
            page.locator("#plist").evaluate("e => { e.scrollTop = e.scrollHeight; }")
            expect(thumbs.last).to_have_attribute("srcdoc", re.compile("craftNav"))
            expect(page.frame_locator(".th:last-child iframe").locator("#screen")).to_have_text("s40")

            page.get_by_role("button", name="All states").click()
            tiles = page.locator(".tile iframe")
            expect(tiles.first).to_have_attribute("srcdoc", re.compile("craftNav"))
            self.assertIsNone(tiles.last.get_attribute("srcdoc"))
            page.locator("#view").evaluate("e => { e.scrollTop = e.scrollHeight; }")
            expect(tiles.last).to_have_attribute("srcdoc", re.compile("craftNav"))
            browser.close()

        self.assertEqual(errors, [])

    def test_state_changes_reach_pages_that_read_the_whole_address_and_pages_that_ignore_it_are_flagged(self) -> None:
        self.write("a-whole", WHOLE, "Direction: reads its whole address.\n\nState list: ?state=locked ?state=moved\n")
        self.write("b-deaf", DEAF, "Direction: ignores its address.\n\nState list: ?state=locked\n")
        self.make()
        errors: list[str] = []

        with sync_playwright() as playwright:
            browser, page = self.open_canvas(playwright, errors)
            whole = page.frame_locator(".card:nth-of-type(1) iframe")
            deaf = page.frame_locator(".card:nth-of-type(2) iframe")
            notes = page.locator(".card .note")

            page.locator(".dsg", has_text="Whole").click()
            page.get_by_role("button", name="Locked", exact=True).click()
            expect(whole.locator("#screen")).to_have_text("locked")
            whole.locator("#move").click()
            expect(page.get_by_role("button", name="Moved", exact=True)).to_have_attribute("aria-current", "true")

            page.locator(".dsg", has_text="Deaf").click()
            page.get_by_role("button", name="Locked", exact=True).click()
            expect(notes.nth(1)).to_be_visible()
            expect(notes.nth(1)).to_contain_text("locked")
            expect(deaf.locator("#screen")).to_have_text("start")
            page.get_by_role("button", name="First state").click()
            expect(notes.nth(1)).to_be_hidden()
            expect(notes.nth(0)).to_be_hidden()
            browser.close()

        self.assertEqual(errors, [])

    def test_the_player_works_a_design_through_window_craftplay(self) -> None:
        self.write("a-player", PLAYER, "Direction: plays its flow.\n\nState list: ?state=signin\n")
        self.write("b-bare", BARE_PLAYER, "Direction: marks a bar and offers nothing.\n")
        self.make()
        errors: list[str] = []

        with sync_playwright() as playwright:
            browser, page = self.open_canvas(playwright, errors)
            frame = page.frame_locator(".card:nth-of-type(1) iframe")
            log, bar, count = frame.locator("#log"), page.locator("#pbar"), page.locator("#p-count")
            toggle = lambda name: bar.get_by_role("button", name=name, exact=True)
            # Only the chosen path's steps are open; each step row is a button, its words in the span.
            steps, done = page.locator(".steps:not([hidden]) .step"), page.locator(".steps:not([hidden]) .step.done")
            words, current = steps.locator("span"), page.locator(".steps:not([hidden]) .step.cur span")

            # A design that plays says so, and its card offers Play; the page's own bar stays out of the way.
            expect(page.locator(".card").nth(0).get_by_role("button", name="Play")).to_be_visible()
            expect(page.locator(".card").nth(1).get_by_role("button", name="Play")).to_be_visible()
            page.get_by_role("button", name="Can play").first.click()
            expect(frame.locator("#screen")).to_have_text("play")
            expect(frame.locator("#bar")).to_be_hidden()
            expect(page.locator("#plist").get_by_role("button", name="Sign in", exact=True)).to_be_visible()
            expect(page.locator("#plist").get_by_role("button", name="Wrong password", exact=True)).to_be_visible()
            expect(page.locator(".th").first).to_be_hidden()
            expect(page.locator("#crumb")).to_have_text("A · Player › Play")

            # Before a path starts the bar keeps its shape, with its controls off.
            expect(bar).to_contain_text("Choose a path to start.")
            for name in ("Start again", "Carry on", "Next step"):
                expect(toggle(name)).to_be_disabled()
            idle_box = bar.bounding_box()
            frame_box = page.locator(".card:nth-of-type(1) .frame").bounding_box()
            self.assertLessEqual(frame_box["y"] + frame_box["height"], idle_box["y"])
            self.assertLessEqual(idle_box["width"], 720)

            # Choosing a path starts it; its steps open under it and the bar follows the page's status.
            page.locator("#plist").get_by_role("button", name="Sign in", exact=True).click()
            expect(log).to_have_text("start main")
            expect(count).to_have_text("Step 1 of 4")
            expect(page.locator("#crumb")).to_have_text("A · Player › Play › Sign in")
            expect(words).to_have_text(["Type the email", "Type a password", "Press Continue", "Type the code"])
            expect(current).to_have_text("Type the email")
            expect(bar.locator(".sg")).to_have_count(4)
            expect(bar.locator(".sg.cur")).to_have_count(1)
            expect(toggle("Pause")).to_be_enabled()
            expect(toggle("Next step")).to_be_disabled()
            self.assertEqual(bar.bounding_box()["height"], idle_box["height"])
            self.assertEqual(bar.bounding_box()["width"], idle_box["width"])

            toggle("Pause").click()
            expect(log).to_have_text("pause")
            expect(toggle("Carry on")).to_be_enabled()
            toggle("Next step").click()
            expect(log).to_have_text("next")
            expect(count).to_have_text("Step 2 of 4")
            expect(current).to_have_text("Type a password")
            expect(done).to_have_count(1)
            expect(bar.locator(".sg.done")).to_have_count(1)
            toggle("Carry on").click()
            expect(log).to_have_text("resume")
            expect(toggle("Pause")).to_be_visible()

            bar.get_by_role("button", name="Step 3: Press Continue").click()
            expect(log).to_have_text("jump 3")
            expect(count).to_have_text("Step 3 of 4")
            expect(toggle("Carry on")).to_be_visible()
            steps.nth(0).click()
            expect(log).to_have_text("jump 1")
            expect(count).to_have_text("Step 1 of 4")

            bar.get_by_label("Reduced motion").check()
            expect(log).to_have_text("reduced true")
            bar.get_by_label("Reduced motion").uncheck()
            expect(log).to_have_text("reduced false")

            # At the end of a path the main button plays it again from the start, and Next step is off.
            steps.nth(3).click()
            expect(log).to_have_text("jump 4")
            expect(count).to_have_text("Step 4 of 4")
            expect(toggle("Play again")).to_be_enabled()
            expect(toggle("Next step")).to_be_disabled()
            expect(done).to_have_count(4)
            toggle("Play again").click()
            expect(log).to_have_text("restart")
            expect(count).to_have_text("Step 1 of 4")
            toggle("Pause").click()
            expect(log).to_have_text("pause")
            toggle("Start again").click()
            expect(log).to_have_text("restart")

            # Another path replaces the steps shown, and the bar draws its own number of segments.
            page.locator("#plist").get_by_role("button", name="Wrong password", exact=True).click()
            expect(log).to_have_text("start wrong")
            expect(bar.locator(".sg")).to_have_count(3)
            expect(steps).to_have_count(3)

            # Back on States, the design shows a still screen again and the player is gone.
            page.get_by_role("button", name="States", exact=True).click()
            expect(frame.locator("#screen")).to_have_text("start")
            expect(bar).to_be_hidden()

            # Marked, but without window.craftPlay: say so rather than show controls that do nothing.
            page.locator(".dsg", has_text="Bare").click()
            page.get_by_role("button", name="Play", exact=True).click()
            expect(page.locator(".card:nth-of-type(2) .note")).to_have_text(
                "This design's play mode does not offer the controls the canvas needs."
            )
            expect(bar).to_be_hidden()

            # Opened on its own, the design shows its own bar.
            page.goto((self.candidates / "b-bare.html").as_uri() + "?state=play")
            expect(page.locator("nav")).to_be_visible()
            browser.close()

        self.assertEqual(errors, [])

    def test_links_and_forms_back_to_a_design_stay_in_the_design(self) -> None:
        self.write("a-homing", HOMING)
        self.make("--title", "Test")
        errors: list[str] = []

        with sync_playwright() as playwright:
            browser, page = self.open_canvas(playwright, errors)
            design = page.frame_locator(".card iframe")
            frame = page.locator(".card iframe").element_handle().content_frame()
            expect(design.locator("#screen")).to_have_text("start")

            # A fragment moves within the page, as it does when the page is opened by itself.
            design.locator("#to-terms").click()
            expect(design.locator("body")).to_have_attribute("data-hash", "#terms")

            # Each of these reloads the design, so wait for the reload and check it shows the design, not the canvas.
            def reloads_on(target: str, screen: str) -> None:
                frame.evaluate("() => { window.before = true; }")
                design.locator(target).click()
                frame.wait_for_function(
                    "s => !window.before && document.readyState === 'complete' && "
                    "!document.getElementById('craft-data') && document.getElementById('screen')?.textContent === s",
                    arg=screen,
                )

            reloads_on("#ask button", "sent")  # a GET form's fields become the address, here naming a state
            reloads_on("#send", "sent")  # a form sent to "#" stays on its screen
            reloads_on("#same", "sent")  # so does a link to "", which reloads the page
            browser.close()
        self.assertEqual(errors, [])

    def test_candidates_change_screens_inside_the_canvas(self) -> None:
        self.write("a-plain", PLAIN)
        self.write("b-pushy", PUSHY)
        self.make("--title", "Test")
        errors: list[str] = []

        with sync_playwright() as playwright:
            browser, page = self.open_canvas(playwright, errors)
            plain = page.frame_locator(".card:nth-of-type(1) iframe")
            pushy = page.frame_locator(".card:nth-of-type(2) iframe")
            thumb = lambda name: page.locator(".th", has_text=name)

            # A state change made inside a frame is followed by the list of states.
            plain.locator("#next").click()
            expect(plain.locator("#screen")).to_have_text("next")
            page.locator(".dsg", has_text="Plain").click()
            expect(thumb("Next")).to_have_attribute("aria-current", "true")
            plain.locator("#set").click()
            expect(plain.locator("#screen")).to_have_text("set")
            expect(thumb("Set")).to_have_attribute("aria-current", "true")
            self.assertNotIn("craft-data", plain.locator("html").inner_html())

            page.locator(".dsg", has_text="Pushy").click()
            pushy.locator("#push").click()
            expect(thumb("Pushed")).to_have_attribute("aria-current", "true")
            # Recorded in place: the candidate was not reloaded.
            self.assertTrue(pushy.locator("body").evaluate("() => window.loadedOnce === true"))
            page.get_by_role("button", name="First state").click()
            expect(pushy.locator("#screen")).to_have_text("start")

            # On the board, a design is dragged by its name and a number key goes to its place.
            page.get_by_role("button", name="All designs").click()
            spot = lambda index: page.locator(".card").nth(index).evaluate("c => [c.offsetLeft, c.offsetTop]")
            name = page.locator(".card .name").first.bounding_box()
            before = page.locator(".card").first.bounding_box()
            page.mouse.move(name["x"] + 5, name["y"] + 5)
            page.mouse.down()
            page.mouse.move(name["x"] + 205, name["y"] + 125, steps=8)
            page.mouse.up()
            after = page.locator(".card").first.bounding_box()
            self.assertAlmostEqual(after["x"] - before["x"], 200, delta=2)
            self.assertAlmostEqual(after["y"] - before["y"], 120, delta=2)
            page.click("h1")
            page.keyboard.press("2")
            page.wait_for_function("() => document.getElementById('view').scrollLeft > 0")
            page.locator("#view").evaluate("e => { e.scrollLeft = 0; }")

            # A rebuild under a new heading with one more candidate reloads the open canvas by itself, and it
            # comes back as the user left it: same places, same screens.
            moved, pushy_spot = spot(0), spot(1)
            self.write("c-added", "<!doctype html><p id=text>Three</p>")
            self.make("--title", "Renamed")
            expect(page.locator(".card")).to_have_count(3)
            self.assertEqual((spot(0), spot(1)), (moved, pushy_spot))
            self.assertGreater(spot(2)[0], pushy_spot[0])
            expect(plain.locator("#screen")).to_have_text("set")

            # Once picked, the canvas opens on the pick alone; with the others brought back, later rebuilds leave it there.
            self.make("--picked", "b")
            expect(page.locator(".card").nth(0)).to_have_css("visibility", "hidden")
            expect(page.locator(".card").nth(1)).to_have_css("visibility", "visible")
            page.get_by_role("button", name="Show other designs").click()
            self.write("c-added", "<!doctype html><p id=text>Three again</p>")
            self.make("--picked", "b")
            expect(page.frame_locator(".card:nth-of-type(3) iframe").locator("#text")).to_have_text("Three again")
            expect(page.locator(".card").nth(0)).to_have_css("visibility", "visible")

            # Open shows the candidate's own page on the screen it was showing, outside any frame. A was
            # dragged partly under B above, so line them up first.
            page.click("#line")
            page.locator(".card").nth(0).get_by_role("link", name="Open").click()
            expect(page).to_have_url(re.compile(r"/candidates/a-plain\.html\?state=set$"))
            expect(page.locator("#screen")).to_have_text("set")

            # Served alone, as a file viewer serves it, the canvas cannot reach those files, so Open makes the design
            # a page of its own from the canvas's copy. It opens on the same screen and still changes screens.
            alone = self.workspace.parent / "alone" / "canvas.html"
            alone.parent.mkdir()
            alone.write_text((self.workspace / "canvas.html").read_text(encoding="utf-8"), encoding="utf-8")
            page.goto(alone.as_uri())
            expect(plain.locator("#screen")).to_have_text("set")
            page.locator(".card").nth(0).get_by_role("link", name="Open").click()
            expect(page).to_have_url(re.compile(r"^blob:"))
            expect(page.locator("#screen")).to_have_text("set")
            page.click("#next")
            expect(page.locator("#screen")).to_have_text("next")

            # Inside a chat, which themes the page, there is nowhere for the design to open, so Open is not offered.
            page.add_init_script("""new MutationObserver((_, watch) => {
                if (!document.documentElement) return;
                document.documentElement.style.setProperty('--background', '#fff');
                watch.disconnect();
            }).observe(document, {childList: true})""")
            page.goto(alone.as_uri())
            expect(page.locator(".card")).to_have_count(3)
            page.wait_for_timeout(1500)
            opens = page.locator("a.btn", has_text="Open")
            expect(opens).to_have_count(4)  # one on each card and one in the bar for a single design
            for link in opens.all():
                expect(link).to_be_hidden()
            browser.close()

        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
