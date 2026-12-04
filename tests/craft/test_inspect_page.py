from __future__ import annotations

import json
import io
import subprocess
import sys
import tempfile
import unittest
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills" / "craft" / "scripts" / "inspect_page.py"


@contextmanager
def fixture_server(routes):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            status, headers, body = routes.get(self.path, (404, {}, b"missing"))
            if status is None:
                self.server.release.wait(20)
                return
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.release = threading.Event()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", requests
    finally:
        server.release.set()
        server.shutdown()
        server.server_close()
        thread.join()


class InspectPageTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.site = self.directory / "site"
        self.site.mkdir()
        self.output = self.directory / "output"

    def fixture(self, markup: str) -> Path:
        page = self.site / "index.html"
        page.write_text("<!doctype html><meta charset=utf-8>" + markup, encoding="utf-8")
        return page

    def inspect(self, command: str, page: Path, *options: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), command, "--file", str(page), "--out", str(self.output), *options],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def report(self, command: str, state: str | None = None) -> dict:
        directory = self.output / state if state else self.output
        return json.loads((directory / f"{command}.json").read_text(encoding="utf-8"))

    def inspect_url(self, command, url, *options):
        return subprocess.run(
            [sys.executable, str(SCRIPT), command, "--url", url, "--out", str(self.output), *options],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )

    def test_url_consent_reject_iframe_hide_and_keep_pixels(self):
        base = '<style>body {margin:0;background:rgb(0,128,0)} .banner {position:fixed;bottom:0;width:100%;height:100px;background:red}</style>'
        onetrust = base + '''<div class="banner" id="onetrust-banner-sdk">We use cookies
            <button id="onetrust-reject-all-handler" onclick="this.parentElement.remove()">Reject all</button>
            <button id="onetrust-accept-btn-handler" onclick="document.body.style.background='blue';this.parentElement.remove()">Accept all</button></div>'''
        iframe = base + '''<iframe class="banner" src="/consent"></iframe>'''
        consent = '''<div id="cookie"><button onclick="window.frameElement.remove()">Accept all cookies</button></div>'''
        # The solid layer is the page's own background, so hiding the banner must leave it.
        solid = '<style>body {background:white !important}</style><div style="position:fixed;inset:0;z-index:-1;background:rgb(0,128,0)"></div>'
        # Only pinned banners count: not a footer cookie link, nor a component named "cmp-" with an OK button.
        lookalikes = base + '''<div class="cmp-teaser"><button onclick="document.body.style.background='blue'">OK</button></div>
            <footer class="privacy-footer"><a href="#prefs">Cookie policy</a></footer>'''
        routes = {"/one": (200, {}, onetrust.encode()), "/frame": (200, {}, iframe.encode()),
                  "/consent": (200, {}, consent.encode()),
                  "/hide": (200, {}, (base + solid + '<div class="banner">We use cookies</div>').encode()),
                  "/lookalikes": (200, {}, lookalikes.encode())}
        with fixture_server(routes) as (url, _):
            for route, options, expected, pixel in [
                ("/one", [], 'clicked "Reject all" (OneTrust)', (0, 128, 0)),
                ("/frame", [], 'clicked "Accept all cookies" (generic)', (0, 128, 0)),
                ("/hide", [], 'hid a cookie banner', (0, 128, 0)),
                ("/lookalikes", [], 'none found', (0, 128, 0)),
                ("/one", ["--keep-banners"], 'kept (--keep-banners)', (255, 0, 0)),
            ]:
                with self.subTest(route=route, options=options):
                    result = self.inspect_url("shot", url + route, "--widths", "320", "--viewport-height", "200", "--fold", *options)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual(self.report("shot")["pages"][0]["consent"], expected)
                    with Image.open(self.output / "shot-320.png") as image:
                        self.assertEqual(image.getpixel((10, 190)), pixel)

    def test_url_bot_check_status_and_load_timeout_stop_first_capture(self):
        with fixture_server({"/bot": (403, {}, b'<title>Just a moment...</title><form id="challenge-form"></form>'),
                             "/passing": (403, {}, b'<title>Just a moment...</title><form id="challenge-form"></form><script>setTimeout(()=>location="/passed",600)</script>'),
                             "/passed": (200, {}, b'<p>Public page <div class="g-recaptcha"></div></p>'),
                             "/stuck": (None, {}, b""), "/missing": (404, {}, b"missing")}) as (url, requests):
            start = time.monotonic()
            result = self.inspect_url("shot", url + "/bot", "--widths", "320,390")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("blocked by a bot check (Cloudflare)", self.report("shot")["error"])
            # The single request shows the second width was never tried; the time only shows the wait ends, with
            # room for a slow browser start when the whole suite runs.
            self.assertLess(time.monotonic() - start, 30)
            self.assertEqual(requests.count("/bot"), 1)
            start = time.monotonic()
            result = self.inspect_url("shot", url + "/stuck", "--load-timeout", "2")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("the page did not load in 2 s", self.report("shot")["error"])
            self.assertLess(time.monotonic() - start, 10)
            result = self.inspect_url("shot", url + "/missing")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(self.report("shot")["error"], "the site answered 404")
            result = self.inspect_url("shot", url + "/passing", "--widths", "320", "--fold")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(self.report("shot")["screenshots"], ["shot-320.png"])

    def test_url_settles_script_fade_and_reveals_below_fold(self):
        markup = b'''<style>body{margin:0;background:white}#hero{height:200px;background:red;opacity:0}
            #section{margin-top:400px;height:200px;background:blue;opacity:0}</style>
            <div id="hero"></div><div id="section"></div><script>
            setTimeout(() => {const start=performance.now();function fade(now){
                hero.style.opacity=Math.min(1,(now-start)/900);if(now-start<900)requestAnimationFrame(fade);
            }requestAnimationFrame(fade)},800);
            new IntersectionObserver(entries=>{if(entries[0].isIntersecting)section.style.opacity=1}).observe(section);
            </script>'''
        with fixture_server({"/": (200, {}, markup)}) as (url, _):
            result = self.inspect_url("shot", url, "--widths", "320", "--viewport-height", "200")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.report("shot")["pages"][0]["settle"].startswith("settled after "))
        with Image.open(self.output / "shot-320.png") as image:
            self.assertEqual(image.getpixel((10, 10)), (255, 0, 0))
            self.assertEqual(image.getpixel((10, 650)), (0, 0, 255))

    def test_image_download_validates_bytes_and_redirects_and_preserves_names(self):
        png = io.BytesIO()
        Image.new("RGB", (17, 23), "red").save(png, format="PNG")
        with fixture_server({"/private": (200, {"Content-Type": "image/png"}, png.getvalue())}) as (private, private_requests):
            routes = {"/shot.png": (200, {"Content-Type": "image/png"}, png.getvalue()),
                      "/html": (200, {"Content-Type": "text/html"}, b"<html>check</html>"),
                      "/fake": (200, {"Content-Type": "image/png"}, b"not png"),
                      "/redirect": (302, {"Location": private + "/private"}, b"")}
            with fixture_server(routes) as (url, _):
                routes["/scheme"] = (302, {"Location": url.replace("http:", "https:") + "/shot.png"}, b"")
                for filename in ["shot.png", "shot-2.png"]:
                    result = self.inspect_url("image", url + "/shot.png")
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    report = self.report("image")
                    self.assertEqual((report["image"], report["width"], report["height"]), (filename, 17, 23))
                    self.assertEqual((self.output / filename).read_bytes(), png.getvalue())
                for route, error in [("/html", "got text/html, not an image"),
                                     ("/fake", "file signature"), ("/redirect", "not a public address"),
                                     ("/scheme", "not a public address")]:
                    result = self.inspect_url("image", url + route)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(error, self.report("image")["error"])
            self.assertEqual(private_requests, [])

    def test_shot_captures_file_states_fold_and_element_box(self) -> None:
        page = self.fixture("""
            <style>
                body { margin: 0; min-height: 1200px; background: white; }
                #paid { display: none; width: 80px; height: 40px; background: red; }
                #bar { position: fixed; bottom: 0; width: 100%; height: 20px; background: blue; }
            </style>
            <div id="paid"></div><div id="bar"></div>
            <script>
                if (new URLSearchParams(location.search).get('state') === 'paid') {
                    document.querySelector('#paid').style.display = 'block';
                }
            </script>
        """)

        result = self.inspect("shot", page, "--states", "open,paid", "--widths", "320", "--viewport-height", "200", "--fold")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with Image.open(self.output / "shot-open-320.png") as image:
            self.assertEqual(image.getpixel((10, 10)), (255, 255, 255))
        with Image.open(self.output / "shot-paid-320.png") as image:
            self.assertEqual(image.size, (320, 200))
            self.assertEqual(image.getpixel((10, 10)), (255, 0, 0))
            self.assertEqual(image.getpixel((10, 199)), (0, 0, 255))

        result = self.inspect("shot", page, "--states", "paid", "--widths", "320", "--clip", "#paid")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with Image.open(self.output / "shot-paid-320.png") as image:
            self.assertEqual(image.size, (80, 40))
            self.assertEqual(image.getpixel((10, 10)), (255, 0, 0))

        for selector, count in [("#missing", 0), ("div", 2)]:
            with self.subTest(selector=selector):
                result = self.inspect("shot", page, "--widths", "320", "--clip", selector)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"matched {count} elements", result.stdout + result.stderr)

    def test_audit_counts_sizes_and_flags_near_duplicates_and_off_system_values(self) -> None:
        page = self.fixture("""
            <style>
                li { font-size: 14px; color: #141414; }
                .large { font-size: 18px; }
                #note { font-size: 13px; color: #161616; margin-left: 1px; }
            </style>
            <ul>
                <li>First</li><li>Second</li><li>Third</li>
                <li class="large">Fourth</li><li class="large">Fifth</li>
                <li id="note">Note</li>
                <li hidden style="font-size: 99px">Hidden</li>
            </ul>
        """)
        tokens = self.directory / "tokens.json"
        tokens.write_text('{"font-size": ["14px", "18px"]}', encoding="utf-8")

        result = self.inspect("audit", page, "--states", "paid", "--tokens", str(tokens))

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        groups = self.report("audit", "paid")["groups"]
        sizes = groups["font-size"]
        self.assertEqual(
            [(entry["value"], entry["count"], entry["flags"]) for entry in sizes],
            [("14px", 3, []), ("18px", 2, []), ("13px", 1, ["near-duplicate of 14px", "off-system"])],
        )
        self.assertEqual(sizes[-1]["examples"], ["li#note"])
        aligned, shifted = groups["left-edge"]
        self.assertEqual((aligned["count"], shifted["count"]), (5, 1))
        self.assertEqual(shifted["value"] - aligned["value"], 1)
        self.assertEqual(shifted["flags"], [f"near-duplicate of {aligned['value']}"])
        self.assertEqual(groups["color"][-1]["flags"], ["near-duplicate of #141414"])
        summary = (self.output / "paid" / "audit.md").read_text(encoding="utf-8")
        self.assertIn("14px x3, 18px x2, 13px x1", summary)
        self.assertIn("`13px` (1, near-duplicate of 14px, off-system): `li#note`", summary)
        self.assertIn(f"`{shifted['value']}` (1, near-duplicate of {aligned['value']}): `li#note`", summary)
        self.assertNotIn("(1, single-use", summary)

    def test_frames_capture_transition_pixels_and_discover_later_animations(self) -> None:
        page = self.fixture("""
            <style>
                #scene { width: 200px; height: 40px; background: white; }
                #panel { transition: transform 400ms linear; width: 40px; height: 40px; background: red; }
                #panel.open { transform: translateX(150px); }
            </style>
            <button>Open</button><div id="scene"><div id="panel"></div></div>
            <span id="timer"></span><span id="ending"></span>
            <script>
                const panel = document.querySelector('#panel');
                document.querySelector('button').onclick = () => {
                    panel.classList.add('open');
                    setTimeout(() => document.querySelector('#timer').animate(
                        {opacity: [0, 1]}, {duration: 200, fill: 'both'}), 100);
                };
                panel.ontransitionend = () => document.querySelector('#ending').animate(
                    {opacity: [0, 1]}, 200);
            </script>
        """)

        result = self.inspect("frames", page, "--action", "click", "--selector", "button", "--clip", "#scene", "--frames", "5")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = self.report("frames")
        self.assertEqual(
            [(item["target"], item["properties"], item["duration"]) for item in report["animations"]],
            [("div#panel", ["transform"], 400), ("span#timer", ["opacity"], 200)],
        )
        self.assertEqual([item["target"] for item in report["late_animations"]], ["span#ending"])
        frames = report["frames"]
        self.assertEqual([frame["time"] for frame in frames], [0, 100, 200, 300, 400])
        self.assertAlmostEqual(float(frames[2]["values"][1]["opacity"]), 0.5, delta=0.08)
        for frame, colors in [
            (frames[0], [(255, 0, 0), (255, 255, 255)]),
            (frames[-1], [(255, 255, 255), (255, 0, 0)]),
        ]:
            with Image.open(self.output / frame["image"]) as image:
                self.assertEqual([image.getpixel((x, 20)) for x in (2, 187)], colors)
        with Image.open(self.output / "strip.png") as image:
            self.assertEqual(image.width, 1000)
            self.assertEqual(
                [image.getpixel((x, 20)) for x in (2, 187, 802, 987)],
                [(255, 0, 0), (255, 255, 255), (255, 255, 255), (255, 0, 0)],
            )

    def test_tab_order_records_accessible_names_and_visible_focus_changes(self) -> None:
        page = self.fixture("""
            <style>
                button:focus { outline: 3px solid blue; }
                #plain:focus { outline: none; }
            </style>
            <button id="save" aria-label="Save changes">Save</button>
            <button id="plain">Cancel</button>
            <button id="submit">Submit</button>
        """)

        result = self.inspect("tab-order", page, "--states", "paid")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        stops = self.report("tab-order", "paid")["stops"]
        self.assertEqual(
            [(stop["selector"], stop["role"], stop["name"], stop["visible_focus"]) for stop in stops],
            [("button#save", "button", "Save changes", True),
             ("button#plain", "button", "Cancel", False),
             ("button#submit", "button", "Submit", True)],
        )
        summary = (self.output / "paid" / "tab-order.md").read_text(encoding="utf-8")
        self.assertIn("2. `button#plain`", summary)
        self.assertIn("no visible focus indicator", summary)
        with Image.open(self.output / "paid" / "strip.png") as image:
            self.assertEqual(image.format, "PNG")
            colors = image.crop((0, 0, 40, 40)).getcolors(maxcolors=1600)
            self.assertIn((0, 0, 255), [color for _, color in colors])

    def test_file_root_rejects_outside_input_and_blocks_external_requests(self) -> None:
        outside = self.directory / "outside.svg"
        outside.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")

        result = self.inspect("audit", outside, "--root", str(self.site))

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("outside --root", result.stderr)
        self.assertFalse(self.output.exists())

        # A port Chromium allows, so the script's own policy must do the blocking.
        loopback = "http://127.0.0.1:8765/"
        page = self.fixture(f'<img src="../outside.svg"><img src="{loopback}"><p>Visible text</p>')
        result = self.inspect("audit", page)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        blocked = {entry["url"]: entry["reason"] for entry in self.report("audit")["blocked_requests"]}
        outside_url = outside.resolve().as_uri()
        self.assertEqual(set(blocked), {outside_url, loopback})
        self.assertIn("outside", blocked[outside_url].lower())
        self.assertIn("not a public address", blocked[loopback])
        self.assertIn("Blocked requests: 2", result.stdout)

    def test_shot_reports_local_files_the_page_names_but_cannot_find(self) -> None:
        (self.site / "here.css").write_text("body { background: white; }", encoding="utf-8")
        (self.directory / "outside.css").write_text("body { color: black; }", encoding="utf-8")
        page = self.fixture(
            '<link rel="stylesheet" href="here.css"><link rel="stylesheet" href="styles/gone.css">'
            '<link rel="stylesheet" href="../outside.css"><img src="gone.png"><p>Visible text</p>'
        )

        result = self.inspect("shot", page, "--widths", "320")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = self.report("shot")
        site = self.site.resolve()  # The long form of the path, as the browser reports it.
        gone = [(site / "styles" / "gone.css").as_uri(), (site / "gone.png").as_uri()]
        # Files that load, and files the root blocks, are not missing.
        self.assertEqual(report["missing_files"], sorted(gone))
        self.assertEqual([entry["url"] for entry in report["blocked_requests"]],
                         [(self.directory / "outside.css").resolve().as_uri()])
        self.assertIn("Missing files: 2", result.stdout)

    def walk(self, plan: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "walkthrough", "--plan", str(plan), "--out", str(self.output)],
            cwd=ROOT, capture_output=True, text=True, timeout=180,
        )

    def test_walkthrough_captures_every_planned_state_and_motion_at_each_width(self) -> None:
        self.fixture("""
            <style>
                body { margin: 0; background: white; }
                #empty { display: none; position: fixed; top: 0; right: 0; width: 40px; height: 40px; background: blue; }
                #panel { transition: transform 300ms linear; width: 40px; height: 40px; background: red; }
                #panel.open { transform: translateX(100px); }
            </style>
            <button>Open</button><div id="panel"></div><p id="still">Still</p><div id="empty"></div>
            <script>
                if (new URLSearchParams(location.search).get('state') === 'empty') {
                    document.querySelector('#empty').style.display = 'block';
                }
                document.querySelector('button').onclick = () => document.querySelector('#panel').classList.add('open');
            </script>
        """)
        plan = self.site / "walkthrough.json"
        plan.write_text(json.dumps({
            "page": "index.html",
            "widths": [320, 240],
            "states": {"empty": "Nothing yet"},
            "motion": [
                {"name": "open-panel", "state": "empty", "action": "click", "selector": "button"},
                {"name": "hover-text", "action": "hover", "selector": "#still"},
            ],
        }), encoding="utf-8")

        result = self.walk(plan)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for width in (320, 240):
            with Image.open(self.output / "states" / f"shot-{width}.png") as image:
                self.assertNotEqual(image.getpixel((width - 10, 10)), (0, 0, 255))
            with Image.open(self.output / "states" / f"shot-empty-{width}.png") as image:
                self.assertEqual(image.getpixel((width - 10, 10)), (0, 0, 255))
            frames = json.loads((self.output / "motion" / "open-panel" / str(width) / "frames.json").read_text(encoding="utf-8"))
            self.assertEqual([item["properties"] for item in frames["animations"]], [["transform"]])
            self.assertTrue((self.output / "motion" / "open-panel" / str(width) / "strip.png").is_file())
        self.assertIn("Walkthrough: 2 states at 320, 240, 2 motion entries.", result.stdout)
        self.assertIn("Total blocked requests: 0", result.stdout)
        self.assertIn("Total missing files: 0", result.stdout)
        # Hovering plain text moves nothing, so the summary names it, as it would a wrong selector.
        self.assertIn("Motion with no animation: 2\n  hover-text at 320\n  hover-text at 240\nFailed: 0", result.stdout)

    def test_walkthrough_rejects_a_plan_it_cannot_follow(self) -> None:
        self.fixture("<p>Page</p>")
        (self.directory / "outside.html").write_text("<p>Outside</p>", encoding="utf-8")
        plan = self.site / "walkthrough.json"
        for body, message in [
            ({"page": "index.html", "motion": [{"name": "open", "state": "typo", "action": "click", "selector": "p"}]},
             "state 'typo' is not in \"states\""),
            ({"page": "index.html", "motion": [{"name": "a/b", "action": "click", "selector": "p"}]},
             "must be usable as a file or folder name"),
            ({"page": "index.html", "motion": [{"name": "open", "action": "drag", "selector": "p"}]},
             "must be click, hover, or focus"),
            ({"page": "index.html", "widths": [0]}, "positive whole numbers"),
            ({"page": "../outside.html"}, "outside --root"),
        ]:
            with self.subTest(message=message):
                plan.write_text(json.dumps(body), encoding="utf-8")
                result = self.walk(plan)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
