"""Capture pages, audit visual values, sample animations, walk a prototype through its plan, or save hosted images.

URL pages dismiss consent banners and settle before capture; local files are unchanged.
"""

from __future__ import annotations

import argparse
import base64
import ipaddress
import json
import re
import selectors
import socket
import socketserver
import threading
import time
from contextlib import contextmanager
from http.client import parse_headers
from math import dist
from pathlib import Path
from urllib.parse import unquote_plus, urlencode, urljoin, urlsplit
from urllib.request import url2pathname

from playwright.sync_api import Error, TimeoutError as PlaywrightTimeout, sync_playwright


TOKEN_GROUPS = {
    "font-size": "font-size",
    "font-weight": "font-weight",
    "font-family": "font-family",
    "color": "color",
    "background-color": "color",
    "border-color": "color",
    "padding": "spacing",
    "margin": "spacing",
    "gap": "spacing",
    "row-gap": "spacing",
    "column-gap": "spacing",
    "border-radius": "radius",
    "box-shadow": "shadow",
}


def origin(url):
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https", "ws", "wss"} or not parts.hostname:
        raise ValueError(f"Expected a network URL with a host: {url}")
    port = parts.port
    if port is None:
        port = 443 if parts.scheme in {"https", "wss"} else 80
    return parts.scheme, parts.hostname, port


NAT64_PREFIX = ipaddress.ip_network("64:ff9b::/96")


def resolve(endpoint):
    _, host, port = endpoint
    try:
        return socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as error:
        raise ValueError(f"Cannot resolve host {host}: {error}") from error


def embedded_ipv4(ip):
    # IPv6 forms that carry an IPv4 address reach that IPv4 host, so judge the IPv4 address.
    if not isinstance(ip, ipaddress.IPv6Address):
        return ip
    if ip.ipv4_mapped:
        return ip.ipv4_mapped
    if ip.sixtofour:
        return ip.sixtofour
    if ip.teredo:
        return ip.teredo[1]
    if ip in NAT64_PREFIX or int(ip) >> 32 == 0:
        return ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    return ip


def network_addresses(endpoint, allowed_origin, allowed_addresses=None):
    if endpoint == allowed_origin and allowed_addresses is not None:
        # Resolved once at startup, so a later DNS answer cannot point the target elsewhere.
        return allowed_addresses
    addresses = resolve(endpoint)
    if endpoint != allowed_origin:
        for _, _, _, _, address in addresses:
            ip = embedded_ipv4(ipaddress.ip_address(address[0]))
            # Allow only globally routable unicast addresses. Python counts some multicast as global.
            if not ip.is_global or ip.is_multicast:
                raise ValueError(f"Address {ip} is not a public address")
    return addresses


class NetworkProxy(socketserver.StreamRequestHandler):
    rbufsize = 0

    # Chromium can follow redirects without calling Playwright's route handler again.
    # Proxy connections check every destination and connect to the checked IP directly.
    def handle(self):
        try:
            self.proxy_request()
        except (ConnectionError, TimeoutError):
            # Chromium can close a speculative or cancelled request mid-transfer.
            return

    def proxy_request(self):
        self.connection.settimeout(30)
        request_line = self.rfile.readline(65537).decode("ascii")
        if not request_line:
            return
        method, target, version = request_line.split()
        headers = parse_headers(self.rfile)
        url = f"https://{target}/" if method == "CONNECT" else target
        try:
            endpoint = origin(url)
            # Playwright's image client tunnels HTTP too. The named host and port
            # still use only their startup addresses, regardless of tunnel protocol.
            allowed = self.server.allowed_origin
            if self.server.tunnel_http and method == "CONNECT" and allowed and endpoint[1:] == allowed[1:]:
                endpoint = allowed
            addresses = network_addresses(endpoint, self.server.allowed_origin, self.server.allowed_addresses)
        except ValueError as error:
            self.server.denials.append((url, str(error), method == "CONNECT"))
            self.connection.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            return

        for family, kind, protocol, _, address in addresses:
            with socket.socket(family, kind, protocol) as upstream:
                upstream.settimeout(30)
                try:
                    upstream.connect(address)
                except OSError:
                    continue
                if method == "CONNECT":
                    self.connection.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                else:
                    self.forward_request(upstream, method, url, version, headers)
                self.relay(upstream)
                return
        self.connection.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")

    @staticmethod
    def forward_request(upstream, method, url, version, headers):
        parts = urlsplit(url)
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        request = [f"{method} {path} {version}", f"Host: {parts.netloc}"]
        for name, value in headers.items():
            if name.lower() not in {"host", "connection", "proxy-connection", "proxy-authorization"}:
                request.append(f"{name}: {value}")
        if "upgrade" in headers.get("Connection", "").lower().split(","):
            request.append("Connection: Upgrade")
        else:
            request.append("Connection: close")
        upstream.sendall(("\r\n".join(request) + "\r\n\r\n").encode("latin-1"))

    def relay(self, upstream):
        with selectors.DefaultSelector() as ready:
            ready.register(self.connection, selectors.EVENT_READ, upstream)
            ready.register(upstream, selectors.EVENT_READ, self.connection)
            while ready.get_map():
                events = ready.select(timeout=30)
                if not events:
                    return
                for key, _ in events:
                    data = key.fileobj.recv(65536)
                    if data:
                        key.data.sendall(data)
                    else:
                        ready.unregister(key.fileobj)
                        key.data.shutdown(socket.SHUT_WR)


@contextmanager
def network_proxy(allowed_origin, tunnel_http=False):
    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), NetworkProxy) as server:
        server.daemon_threads = True
        server.allowed_origin = allowed_origin
        server.tunnel_http = tunnel_http
        server.allowed_addresses = resolve(allowed_origin) if allowed_origin is not None else None
        server.denials = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_address[1]}", server.denials
        finally:
            server.shutdown()
            thread.join()


def file_path(url):
    parts = urlsplit(url)
    if parts.netloc not in {"", "localhost"}:
        raise ValueError("File URL uses a network host")
    path = Path(url2pathname(parts.path))
    if path.drive.startswith("\\\\"):
        raise ValueError("File URL uses a network share")
    return path.resolve()


def watch_requests(context, root, allowed_origin, blocked, missing):
    network_urls = {}

    def check_network(url):
        try:
            network_addresses(origin(url), allowed_origin)
        except ValueError as error:
            return str(error)
        return None

    def record_network_url(request):
        if urlsplit(request.url).scheme in {"https", "wss"}:
            network_urls.setdefault(origin(request.url)[1:], set()).add(request.url)

    def record_failure(request):
        # Chromium can reject a port before dispatching it to the route or proxy.
        if request.failure == "net::ERR_UNSAFE_PORT":
            reason = check_network(request.url)
            if reason:
                blocked.append({"url": request.url, "reason": reason})
        # A page copied to a new folder keeps loading, but anything it names by a path that no
        # longer resolves silently drops out of the picture. Report it so the copy can be fixed.
        elif request.failure == "net::ERR_FILE_NOT_FOUND" and urlsplit(request.url).scheme == "file":
            missing.append(request.url)

    def check_file(url):
        if urlsplit(url).scheme != "file":
            return None
        try:
            if root is None or not file_path(url).is_relative_to(root):
                return "File path resolves outside the allowed root"
        except (OSError, RuntimeError, ValueError) as error:
            return str(error)
        return None

    def route_request(route):
        url = route.request.url
        reason = check_file(url) if urlsplit(url).scheme == "file" else check_network(url)
        if reason:
            blocked.append({"url": url, "reason": reason})
            route.abort("blockedbyclient")
        else:
            route.continue_()

    def record_file_redirect(response):
        if 300 <= response.status < 400:
            location = response.headers.get("location")
            if location:
                url = urljoin(response.url, location)
                reason = check_file(url)
                if reason:
                    blocked.append({"url": url, "reason": reason})

    def route_websocket(route):
        try:
            network_addresses(origin(route.url), None)
        except ValueError as error:
            blocked.append({"url": route.url, "reason": str(error)})
            route.close()
        else:
            route.connect_to_server()

    context.on("request", record_network_url)
    context.on("requestfailed", record_failure)
    context.on("response", record_file_redirect)
    context.route(re.compile(r"^(file|https?)://"), route_request)
    context.route_web_socket("**/*", route_websocket)
    return network_urls


SELECTOR_HELPER = r"""
function shortSelector(element) {
    const path = [];
    for (let node = element; node && path.length < 3; node = node.parentElement) {
        const tag = node.localName;
        if (node.id) {
            path.unshift(`${tag}#${CSS.escape(node.id)}`);
            break;
        }
        const firstClass = node.classList[0];
        path.unshift(firstClass ? `${tag}.${CSS.escape(firstClass)}` : tag);
    }
    return path.join(' > ');
}
"""


AUDIT_PAGE = r"""tokens => {
    SELECTOR_HELPER
    const groups = {};
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 1;
    const pixel = canvas.getContext('2d', {willReadFrequently: true});
    const colorCache = new Map();

    function hexColor(value) {
        if (colorCache.has(value)) return colorCache.get(value);
        pixel.clearRect(0, 0, 1, 1);
        pixel.fillStyle = '#000';
        pixel.fillStyle = value;
        pixel.fillRect(0, 0, 1, 1);
        const alpha = pixel.getImageData(0, 0, 1, 1).data[3];
        // Read RGB with full opacity to avoid losing precision to premultiplication.
        pixel.fillStyle = `color(from ${pixel.fillStyle} srgb r g b / 1)`;
        pixel.fillRect(0, 0, 1, 1);
        const rgb = Array.from(pixel.getImageData(0, 0, 1, 1).data.slice(0, 3));
        if (alpha !== 255) rgb.push(alpha);
        const result = '#' + rgb.map(channel => channel.toString(16).padStart(2, '0')).join('');
        colorCache.set(value, result);
        return result;
    }

    function firstFamily(value) {
        const match = value.match(/^\s*(?:"([^"]*)"|'([^']*)'|([^,]*))/);
        return (match[1] ?? match[2] ?? match[3]).trim();
    }

    function* elements(root) {
        for (const element of root.querySelectorAll('*')) {
            yield element;
            if (element.shadowRoot) yield* elements(element.shadowRoot);
        }
    }

    for (const element of elements(document)) {
        const box = element.getBoundingClientRect();
        const style = getComputedStyle(element);
        if (!box.width || !box.height || style.display === 'none' ||
            ['hidden', 'collapse'].includes(style.visibility)) continue;
        const example = shortSelector(element);
        const seen = new Set();

        function add(group, value) {
            const key = `${group}:${value}`;
            if (seen.has(key)) return;
            seen.add(key);
            const values = groups[group] ??= {};
            if (!Object.hasOwn(values, value)) {
                Object.defineProperty(values, value, {value: {count: 0, examples: []}, enumerable: true});
            }
            const item = values[value];
            item.count++;
            if (item.examples.length < 3 && !item.examples.includes(example)) item.examples.push(example);
        }

        if (Array.from(element.childNodes).some(node => node.nodeType === Node.TEXT_NODE && node.textContent.trim())) {
            add('font-family', firstFamily(style.fontFamily));
            for (const property of ['font-size', 'font-weight', 'line-height', 'letter-spacing']) {
                add(property, style.getPropertyValue(property));
            }
            add('color', hexColor(style.color));
            const left = box.left + scrollX + (parseFloat(style.borderLeftWidth) || 0) + (parseFloat(style.paddingLeft) || 0);
            add('left-edge', Math.round(left));
        }
        const background = hexColor(style.backgroundColor);
        if (!background.endsWith('00') || background.length === 7) add('background-color', background);
        for (const side of ['top', 'right', 'bottom', 'left']) {
            if (parseFloat(style.getPropertyValue(`border-${side}-width`)) > 0) {
                add('border-color', hexColor(style.getPropertyValue(`border-${side}-color`)));
            }
            for (const property of ['padding', 'margin']) {
                const value = style.getPropertyValue(`${property}-${side}`);
                if (Math.abs(parseFloat(value)) > 0) add(property, value);
            }
        }
        for (const corner of ['top-left', 'top-right', 'bottom-right', 'bottom-left']) {
            const radius = style.getPropertyValue(`border-${corner}-radius`);
            if (radius.split(' ').some(value => Math.abs(parseFloat(value)) > 0)) add('border-radius', radius);
        }
        if (style.boxShadow !== 'none') add('box-shadow', style.boxShadow);
        for (const property of ['gap', 'row-gap', 'column-gap']) {
            for (const value of style.getPropertyValue(property).split(' ')) {
                if (Math.abs(parseFloat(value)) > 0) add(property, value);
            }
        }
    }
    if (tokens.color) tokens.color = tokens.color.map(hexColor);
    if (tokens['font-family']) tokens['font-family'] = tokens['font-family'].map(firstFamily);
    return {groups, tokens};
}""".replace("SELECTOR_HELPER", SELECTOR_HELPER)


INSTALL_ANIMATION_CAPTURE = r"""() => {
    SELECTOR_HELPER
    const nextRender = requestAnimationFrame.bind(window);
    const captured = new Map();
    const limit = 100;
    let capped = false;
    let seeking = false;

    function discover(time) {
        for (const animation of document.getAnimations()) {
            const effect = animation.effect;
            if (!effect?.target || captured.has(animation)) continue;
            if (captured.size === limit) {
                capped = true;
                break;
            }
            const target = effect.target;
            const pseudo = effect.pseudoElement;
            const timing = effect.getTiming();
            const {duration} = effect.getComputedTiming();
            const keyframes = effect.getKeyframes();
            const properties = new Set();
            const easings = new Set();
            for (const {offset, computedOffset, easing, composite, ...values} of keyframes) {
                easings.add(easing);
                for (const name of Object.keys(values)) {
                    properties.add(name.startsWith('--') ? name : name.replace(/[A-Z]/g, letter => '-' + letter.toLowerCase()));
                }
            }
            animation.pause();
            captured.set(animation, {target, pseudo, finished: false, finite: Number.isFinite(timing.iterations), details: {
                target: shortSelector(target) + (pseudo ?? ''),
                properties: [...properties], duration, delay: timing.delay,
                easing: timing.easing === 'linear' && easings.size ? [...easings].join(', ') : timing.easing,
                start: time,
                end: Math.max(time, time + timing.delay + duration * (Number.isFinite(timing.iterations) ? timing.iterations : 1)),
            }});
        }
    }

    globalThis.craftArmAnimations = (element, action) => {
        const event = {click: 'click', hover: 'mouseover', focus: 'focusin'}[action];
        element.addEventListener(event, () => nextRender(() => {
            if (!seeking) discover(0);
        }), {once: true, capture: true});
    };

    globalThis.craftSeekAnimations = async time => {
        seeking = true;
        discover(time);
        // A pending pause can still let the compositor advance during a screenshot.
        await Promise.all(Array.from(captured.keys(), animation => animation.ready));
        let finished = false;
        for (const [animation, entry] of captured) {
            if (entry.finished) continue;
            const {details} = entry;
            animation.currentTime = time - details.start;
            if (entry.finite && time >= details.end && animation.playState !== 'idle' && animation.playbackRate !== 0) {
                animation.finish();
                entry.finished = finished = true;
            }
        }
        if (finished) {
            // Let native finish and transitionend handlers run before looking for their animations.
            await new Promise(resolve => nextRender(() => nextRender(resolve)));
            const count = captured.size;
            discover(time);
            if (captured.size > count) return globalThis.craftSeekAnimations(time);
        }
        return {animations: Array.from(captured.values(), ({details}) => details), capped};
    };

    globalThis.craftAnimationValues = () => {
        return Array.from(captured.values(), ({target, pseudo, details}) => {
            const computed = getComputedStyle(target, pseudo);
            return Object.fromEntries(details.properties.map(property => [property, computed.getPropertyValue(property)]));
        });
    };
}""".replace("SELECTOR_HELPER", SELECTOR_HELPER)


def value_distance(group, value, other):
    if group in {"color", "background-color", "border-color"}:
        if value[7:] != other[7:]:
            return None
        rgb = [int(value[index:index + 2], 16) for index in (1, 3, 5)]
        other_rgb = [int(other[index:index + 2], 16) for index in (1, 3, 5)]
        # Distance 8 on 0–255 RGB channels catches small shade differences.
        distance = dist(rgb, other_rgb)
        return distance if distance <= 8 else None
    if group not in {
        "font-size", "line-height", "letter-spacing", "padding", "margin",
        "gap", "row-gap", "column-gap", "border-radius", "left-edge",
    }:
        return None
    pattern = r"-?\d+(?:\.\d+)?" if group == "left-edge" else r"-?\d+(?:\.\d+)?px"
    values = value.split()
    others = other.split()
    if len(values) != len(others) or not all(re.fullmatch(pattern, part) for part in values + others):
        return None
    distances = []
    for first, second in zip(values, others):
        number = float(first.removesuffix("px"))
        reference = float(second.removesuffix("px"))
        distance = abs(number - reference)
        if distance > max(2, abs(reference) * 0.1):
            return None
        distances.append(distance)
    return max(distances)


def audit(page, tokens, output):
    result = page.evaluate(AUDIT_PAGE, tokens)
    groups = {}
    markdown = ["# Visual audit", ""]
    for group, values in sorted(result["groups"].items()):
        allowed = result["tokens"].get(TOKEN_GROUPS.get(group))
        entries = []
        ordered = sorted(values.items(), key=lambda item: (-item[1]["count"], item[0]))
        for value, usage in ordered:
            flags = []
            nearest = None
            nearest_distance = float("inf")
            for other, common in ordered:
                if common["count"] <= usage["count"]:
                    break
                distance = value_distance(group, value, other)
                if distance is not None and distance < nearest_distance:
                    nearest, nearest_distance = other, distance
            if nearest is not None:
                flags.append(f"near-duplicate of {nearest}")
            if allowed is not None and value not in allowed:
                flags.append("off-system")
            if group == "left-edge":
                value = int(value)
            entries.append({"value": value, **usage, "flags": flags})
        groups[group] = entries
        single = sum(entry["count"] == 1 for entry in entries)
        off_system = sum("off-system" in entry["flags"] for entry in entries)
        # The model reads this file as plain text, so list every value with its count
        # and keep selectors unescaped; HTML entities would only add noise.
        all_values = ", ".join(f"{entry['value']} x{entry['count']}" for entry in entries)
        markdown.extend([
            f"## {group}",
            "",
            f"{len(entries)} distinct, {single} single-use, {off_system} off-system: {all_values}",
            "",
        ])
        for entry in entries:
            if entry["flags"]:
                examples = ", ".join(f"`{example}`" for example in entry["examples"])
                flags = ", ".join(entry["flags"])
                markdown.append(f"- `{entry['value']}` ({entry['count']}, {flags}): {examples}")
        markdown.append("")
    path = output / "audit.md"
    path.write_text("\n".join(markdown), encoding="utf-8")
    return {"groups": groups}, [path], f"Audited {len(groups)} visual property groups."


def capture_strip(context, images, captions, output):
    figures = []
    for image, caption in zip(images, captions):
        encoded = base64.b64encode(image.read_bytes()).decode("ascii")
        figures.append(f'<figure><img src="data:image/png;base64,{encoded}"><figcaption>{caption}</figcaption></figure>')
    strip = context.new_page()
    try:
        strip.set_content("""<!doctype html><meta charset="utf-8"><style>
            body { margin: 0; display: flex; width: max-content; font: 14px sans-serif; background: white; color: black; }
            figure { margin: 0; }
            img { display: block; }
            figcaption { text-align: center; padding: 5px; }
            </style>""" + "".join(figures), wait_until="load")
        path = output / "strip.png"
        strip.locator("body").screenshot(path=path)
        return path
    finally:
        strip.close()


def frames(page, context, args, output):
    page.evaluate(INSTALL_ANIMATION_CAPTURE)
    now = page.evaluate("Date.now()")
    page.clock.install(time=now)
    page.clock.pause_at(now + 1000)
    element = page.locator(args.selector)
    element.evaluate("(element, action) => craftArmAnimations(element, action)", args.action)
    if args.action == "click":
        element.click()
    elif args.action == "hover":
        element.hover()
    else:
        element.focus()
    state = page.evaluate("craftSeekAnimations(0)")
    note = "Animations driven only by requestAnimationFrame are not captured."
    # With no immediate animation, allow a short window for an interaction's timers.
    end = max((animation["end"] for animation in state["animations"]), default=1000)
    step = max(16, end / 240)
    clip = page.locator(args.clip) if args.clip else None
    samples = []
    images = []
    pending_images = []
    time = 0
    for index in range(args.frames):
        target_time = end * index / (args.frames - 1)
        while time < target_time:
            next_time = min(time + step, target_time)
            for animation in state["animations"]:
                if time < animation["end"] < next_time:
                    next_time = animation["end"]
            elapsed = int(next_time) - int(time)
            if elapsed:
                page.clock.run_for(elapsed)
            time = next_time
            state = page.evaluate("time => craftSeekAnimations(time)", time)
        values = page.evaluate("craftAnimationValues()")
        path = output / f"frame-{index + 1:02}.png"
        screenshot = page.screenshot if clip is None else clip.screenshot
        if state["animations"]:
            for pending_path, png in pending_images:
                pending_path.write_bytes(png)
            pending_images.clear()
            screenshot(path=path)
        else:
            pending_images.append((path, screenshot()))
        samples.append({"time": time, "values": values, "image": path.name})
        images.append(path)
    if not state["animations"]:
        message = "No animations found."
        return {"animations": [], "frames": [], "late_animations": [], "message": message}, [], f"{message} {note}"

    animations, late = [], []
    for animation in state["animations"]:
        if animation["start"] + max(0, animation["delay"]) >= end and end > 0:
            late.append(animation)
        else:
            animations.append(animation)
    for sample in samples:
        sample["values"] = [
            values for animation, values in zip(state["animations"], sample["values"]) if animation not in late
        ]
    strip = capture_strip(context, images, [f"{sample['time']:.2f} ms" for sample in samples], output)
    summary = f"Captured {len(samples)} frames across {len(animations)} animations. {note}"
    data = {"animations": animations, "frames": samples, "late_animations": late}
    if state["capped"]:
        data["animation_limit_reached"] = True
    return data, [*images, strip], summary


INSTALL_TAB_CAPTURE = r"""() => {
    SELECTOR_HELPER
    let first;
    let before;

    function focusStyle(element) {
        const style = getComputedStyle(element);
        const outline = style.outlineStyle === 'none' ? '' : style.outline + ' ' + style.outlineOffset;
        const borders = ['top', 'right', 'bottom', 'left'].map(side => {
            return style.getPropertyValue(`border-${side}-style`) === 'none' ? '' :
                style.getPropertyValue(`border-${side}`);
        });
        return [outline, style.boxShadow, ...borders, style.backgroundColor, style.backgroundImage].join('|');
    }

    function snapshot(root) {
        for (const element of root.querySelectorAll('*')) {
            before.set(element, focusStyle(element));
            if (element.shadowRoot) snapshot(element.shadowRoot);
        }
    }

    globalThis.craftActiveElement = () => {
        let element = document.activeElement;
        while (element?.shadowRoot?.activeElement) element = element.shadowRoot.activeElement;
        return element;
    };
    globalThis.craftBeforeTab = () => {
        before = new WeakMap();
        snapshot(document);
    };
    globalThis.craftTabStop = () => {
        const element = globalThis.craftActiveElement();
        if (!element || element === document.body || element === document.documentElement || element === first) return null;
        first ??= element;
        const unfocused = before.get(element);
        return {
            selector: shortSelector(element),
            visible_focus: unfocused !== undefined && focusStyle(element) !== unfocused,
        };
    };
    globalThis.craftFocusClip = () => {
        const element = globalThis.craftActiveElement();
        const box = element.getBoundingClientRect();
        const style = getComputedStyle(element);
        const padding = Math.max(8, parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset));
        const x = Math.max(0, Math.floor(box.left - padding));
        const y = Math.max(0, Math.floor(box.top - padding));
        const width = Math.min(innerWidth, Math.ceil(box.right + padding)) - x;
        const height = Math.min(innerHeight, Math.ceil(box.bottom + padding)) - y;
        return width > 0 && height > 0 ? {x, y, width, height} : null;
    };
    if (document.activeElement !== document.body) {
        const tabindex = document.body.getAttribute('tabindex');
        document.body.tabIndex = -1;
        document.body.focus({preventScroll: true});
        if (tabindex === null) document.body.removeAttribute('tabindex');
        else document.body.setAttribute('tabindex', tabindex);
    }
    scrollTo({top: 0, left: 0, behavior: 'instant'});
}""".replace("SELECTOR_HELPER", SELECTOR_HELPER)


def focused_accessibility(session):
    result = session.send("Runtime.evaluate", {"expression": "craftActiveElement()"})
    object_id = result["result"]["objectId"]
    try:
        tree = session.send("Accessibility.getPartialAXTree", {"objectId": object_id, "fetchRelatives": False})
        node = tree["nodes"][0]
        return node.get("role", {}).get("value", ""), node.get("name", {}).get("value", "")
    finally:
        session.send("Runtime.releaseObject", {"objectId": object_id})


def tab_order(page, context, args, output):
    page.evaluate(INSTALL_TAB_CAPTURE)
    session = context.new_cdp_session(page)
    stops = []
    images = []
    captions = []
    markdown = ["# Tab order", ""]
    for index in range(1, args.max + 1):
        page.evaluate("craftBeforeTab()")
        page.keyboard.press("Tab")
        stop = page.evaluate("craftTabStop()")
        if stop is None:
            break
        role, name = focused_accessibility(session)
        stop.update(role=role, name=name)
        stops.append(stop)
        indicator = "visible focus indicator" if stop["visible_focus"] else "no visible focus indicator"
        markdown.append(f"{index}. `{stop['selector']}` ({role}, {json.dumps(name, ensure_ascii=False)}) — {indicator}")
        if index <= 12:
            clip = page.evaluate("craftFocusClip()")
            if clip:
                path = output / f"focus-{index:02}.png"
                page.screenshot(path=path, clip=clip)
                images.append(path)
                captions.append(str(index))
    paths = []
    if images:
        paths = [*images, capture_strip(context, images, captions, output)]
    report = output / "tab-order.md"
    report.write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return {"stops": stops}, [report, *paths], f"Captured {len(stops)} keyboard stops."


# Recognise checks only. Never bypass them with stealth, captcha solving, or altered settings.
BOT_CHECKS = [
    ("Cloudflare", "document.querySelector('iframe[src*=\"challenges.cloudflare.com\"], script[src*=\"challenges.cloudflare.com\"], #challenge-form, #challenge-stage, #cf-challenge-running') || /^(Just a moment|Attention Required)/i.test(document.title)"),
    ("DataDome", "document.querySelector('iframe[src*=\"captcha-delivery.com\"]')"),
    ("PerimeterX / HUMAN", "document.querySelector('#px-captcha')"),
    ("Imperva", "/_Incapsula_Resource|Incapsula incident/i.test(document.documentElement.outerHTML)"),
    ("Akamai", "/^Access Denied$/i.test(document.title.trim()) && document.body.innerText.includes('Reference #')"),
]

CONSENT_BUTTONS = [
    ("OneTrust", "reject", "#onetrust-reject-all-handler"),
    ("OneTrust", "accept", "#onetrust-accept-btn-handler"),
    ("Cookiebot", "reject", "#CybotCookiebotDialogBodyButtonDecline"),
    ("Cookiebot", "accept", "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll"),
    ("Didomi", "reject", "#didomi-notice-disagree-button"),
    ("Didomi", "accept", "#didomi-notice-agree-button"),
    ("Usercentrics", "reject", "[data-testid=uc-deny-all-button]"),
    ("Usercentrics", "accept", "[data-testid=uc-accept-all-button]"),
    ("Quantcast", "reject", ".qc-cmp2-summary-buttons button"),
    ("Quantcast", "accept", ".qc-cmp2-summary-buttons button"),
    ("TrustArc", "reject", "#truste-consent-required"),
    ("TrustArc", "accept", "#truste-consent-button"),
    ("Osano", "reject", ".osano-cm-denyAll"),
    ("Osano", "accept", ".osano-cm-accept-all"),
    ("Complianz", "reject", ".cmplz-deny"),
    ("Complianz", "accept", ".cmplz-accept"),
    ("Iubenda", "reject", ".iubenda-cs-reject-btn"),
    ("Iubenda", "accept", ".iubenda-cs-accept-btn"),
    ("Klaro", "reject", ".cm-btn-decline"),
    ("Klaro", "accept", ".cm-btn-accept-all"),
]

# Consent banners sit over the page. Requiring that keeps a footer link, or a site whose
# components are named "cmp-", from being taken for one and hidden.
PINNED = r"""function pinned(element) {
    for (let node = element; node && node.nodeType === 1; node = node.parentElement || node.getRootNode().host) {
        if (node.matches('dialog[open], [aria-modal=true]') ||
            ['fixed', 'sticky'].includes(getComputedStyle(node).position)) return true;
    }
    return false;
}"""

CONSENT_PAGE = r"""({buttons, hide, overlays, framePinned}) => {
    """ + PINNED + r"""
    const rejects = ['reject all', 'reject', 'decline', 'decline all', 'deny', 'refuse',
        'only necessary', 'necessary only', 'use necessary cookies only', 'essential only',
        'only essential', 'continue without accepting'];
    const accepts = ['accept all', 'accept all cookies', 'accept', 'accept cookies', 'allow all',
        'allow all cookies', 'allow cookies', 'i agree', 'agree', 'got it', 'ok', 'okay', 'i understand'];
    const elements = [];
    function collect(root) {
        for (const element of root.querySelectorAll('*')) {
            elements.push(element);
            if (element.shadowRoot) collect(element.shadowRoot);
        }
    }
    collect(document);
    for (const element of elements) element.removeAttribute('data-craft-consent');
    function visible(element) {
        const box = element.getBoundingClientRect();
        const style = getComputedStyle(element);
        return box.width > 0 && box.height > 0 && style.display !== 'none' &&
            style.visibility === 'visible' && style.opacity !== '0';
    }
    function label(element) {
        return (element.innerText || element.value || element.getAttribute('aria-label') || '').trim();
    }
    const containers = elements.filter(element => {
        if (['HTML', 'BODY', 'SCRIPT', 'STYLE'].includes(element.tagName) || !visible(element)) return false;
        const text = element.innerText || '';
        // A page wrapper pinned to the viewport mentions cookies in its footer; a banner is short.
        if (text.length > 3000) return false;
        const named = /cookie|consent|gdpr/i.test(
            [element.id, element.getAttribute('class'), element.getAttribute('aria-label')].join(' '));
        return (named || /cookie/i.test(text)) && (framePinned || pinned(element));
    });
    // A dimming layer lets the page show through; a solid full-screen background does not.
    function dims(style) {
        if (style.backdropFilter !== 'none') return true;
        const alpha = /^rgba\((?:[^,]+,){3}\s*([\d.]+)\)$/.exec(style.backgroundColor);
        const opacity = Number(style.opacity);
        return alpha ? alpha[1] > 0 && alpha[1] < 1 : opacity > 0 && opacity < 1;
    }
    if (hide) {
        if (!containers.length && !overlays) return false;
        for (const element of elements) {
            const box = element.getBoundingClientRect();
            const style = getComputedStyle(element);
            const overlay = style.position === 'fixed' &&
                box.width >= innerWidth * .9 && box.height >= innerHeight * .9 &&
                !element.innerText.trim() && dims(style);
            if (containers.includes(element) || overlay) element.style.setProperty('display', 'none', 'important');
        }
        for (const element of [document.documentElement, document.body]) {
            if (getComputedStyle(element).overflow === 'hidden') element.style.setProperty('overflow', 'auto', 'important');
        }
        return true;
    }
    function mark(element, tool) {
        element.setAttribute('data-craft-consent', 'target');
        return {label: label(element), tool};
    }
    for (const [tool, kind, selector] of buttons) {
        const words = kind === 'reject' ? rejects : accepts;
        const element = elements.find(element => element.matches(selector) && visible(element) &&
            (tool !== 'Quantcast' || words.includes(label(element).toLowerCase())));
        if (element) return mark(element, tool);
    }
    // A link that leaves the page would capture the wrong page.
    const navigates = element => element.matches('a[href]') && !/^\s*(#|javascript:)/i.test(element.getAttribute('href'));
    const controls = elements.filter(element => visible(element) && !navigates(element) &&
        element.matches('button, [role=button], a, input[type=button], input[type=submit]') &&
        containers.some(container => container === element || container.contains(element)));
    for (const words of [rejects, accepts]) {
        const element = controls.find(element => words.includes(label(element).toLowerCase()));
        if (element) return mark(element, 'generic');
    }
    return null;
}"""


def frame_pinned(frame):
    # Inside a consent iframe nothing is pinned; the iframe itself sits over the page.
    if frame.parent_frame is None:
        return False
    return frame.frame_element().evaluate("element => { " + PINNED + " return pinned(element); }")


def clear_consent(page, keep):
    if keep:
        return "kept (--keep-banners)"
    result = "none found"
    for _ in range(3):
        found = False
        for frame in page.frames:
            if frame.is_detached():
                continue
            button = frame.evaluate(CONSENT_PAGE, {"buttons": CONSENT_BUTTONS, "hide": False,
                                                   "framePinned": frame_pinned(frame)})
            if button:
                target = frame.locator('[data-craft-consent="target"]')
                try:
                    target.click(timeout=1500)
                except Error:
                    target.evaluate("element => element.click()")
                result = f'clicked "{button["label"]}" ({button["tool"]})'
                page.wait_for_timeout(600)
                found = True
                break
        if not found:
            break
    hid = False
    for frame in page.frames:
        if not frame.is_detached() and frame.evaluate(CONSENT_PAGE, {"buttons": CONSENT_BUTTONS, "hide": True,
                                                                     "framePinned": frame_pinned(frame)}):
            hid = True
    if not hid:
        return result
    # A consent iframe can have its dimming layer and scroll lock in the parent page.
    page.evaluate(CONSENT_PAGE, {"buttons": CONSENT_BUTTONS, "hide": True, "overlays": True, "framePinned": False})
    return "hid a cookie banner" if result == "none found" else f"{result}, then hid what was left"


def settle_page(page, whole):
    # A first-screen capture needs neither the scroll pass nor the images below the fold,
    # and a lazy image below the fold would hold the wait to its limit.
    if whole:
        for _ in range(30):
            bottom = page.evaluate("""() => {
                scrollBy(0, innerHeight * .8);
                return scrollY + innerHeight >= document.documentElement.scrollHeight;
            }""")
            page.wait_for_timeout(120)
            if bottom:
                break
        page.evaluate("scrollTo(0, 0)")
        page.wait_for_timeout(300)
    page.evaluate("""whole => Promise.race([
        Promise.all(Array.from(document.images).filter(image => whole ||
            image.getBoundingClientRect().top < innerHeight).map(image => image.complete ? null :
            new Promise(resolve => { image.addEventListener('load', resolve, {once:true});
                image.addEventListener('error', resolve, {once:true}); }))),
        new Promise(resolve => setTimeout(resolve, 5000))])""", whole)
    page.evaluate("document.fonts.ready.then(() => undefined)")
    start = time.monotonic()
    previous = page.screenshot()
    while time.monotonic() - start < 4:
        page.wait_for_timeout(400)
        current = page.screenshot()
        if current == previous:
            return f"settled after {round((time.monotonic() - start) * 1000)} ms"
        previous = current
    return "still moving after 4 s"


def bot_check(page):
    for vendor, signal in BOT_CHECKS:
        if page.evaluate(f"() => Boolean({signal})"):
            return vendor
    return None


def ready(page, url, args):
    if args.url is None:
        page.goto(url, wait_until="load")
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready.then(() => undefined)")
        return {"consent": None, "settle": None}
    responses = []

    def main_response(response):
        if response.request.is_navigation_request() and response.frame == page.main_frame:
            responses.append(response)

    page.on("response", main_response)
    try:
        try:
            page.goto(url, wait_until="load", timeout=args.load_timeout * 1000)
        except PlaywrightTimeout as error:
            raise ValueError(f"the page did not load in {args.load_timeout} s; the site may block automated browsers or be slow. Try another source.") from error
        deadline = time.monotonic() + 8
        vendor = None
        while True:
            try:
                vendor = bot_check(page)
            except Error as error:
                # A page or a passing check can navigate between checks. Look again until the deadline.
                if "Execution context was destroyed" not in str(error):
                    raise
            else:
                if not vendor:
                    break
            if time.monotonic() >= deadline:
                break
            page.wait_for_timeout(400)
    finally:
        page.remove_listener("response", main_response)
    if vendor:
        raise ValueError(f"blocked by a bot check ({vendor}). This tool does not get round bot checks; use another source, or save the gallery's hosted image with the image command.")
    if responses and responses[-1].status >= 400:
        raise ValueError(f"the site answered {responses[-1].status}")
    try:
        page.wait_for_load_state("networkidle", timeout=5000)
    except PlaywrightTimeout:
        pass
    consent = clear_consent(page, args.keep_banners)
    print(f"Consent: {consent}")
    settle = settle_page(page, whole=not getattr(args, "fold", False))
    print(f"Settle: {settle}")
    return {"consent": consent, "settle": settle}


def state_url(url, state):
    parts = urlsplit(url)
    query = parts.query.split("&") if parts.query else []
    query = [part for part in query if unquote_plus(part.partition("=")[0]) != "state"]
    query.append(urlencode({"state": state}))
    return parts._replace(query="&".join(query)).geturl()


def shot(page, url, state, args, output):
    paths = []
    pages = []
    for width in args.widths:
        page.set_viewport_size({"width": width, "height": args.viewport_height})
        preparation = ready(page, url, args)
        name = f"shot-{state}-{width}.png" if state is not None else f"shot-{width}.png"
        path = output / name
        if args.clip:
            clip = page.locator(f"css={args.clip}")
            count = clip.count()
            if count != 1:
                raise ValueError(f"--clip {args.clip!r} matched {count} elements. Expected exactly one.")
            clip.screenshot(path=path, animations="disabled")
        else:
            page.screenshot(path=path, full_page=not args.fold, animations="disabled")
        paths.append(path)
        pages.append({"screenshot": name, "url": url, "width": width, **preparation})
    return paths, pages


def capture(browser, args, urls, root, allowed_origin, tokens, output, denials):
    blocked = []
    missing = []
    first_denial = len(denials)
    context = browser.new_context(
        viewport={"width": args.width, "height": 900},
        color_scheme=args.color_scheme,
        reduced_motion="reduce" if args.reduced_motion else "no-preference",
        service_workers="block",
    )
    try:
        network_urls = watch_requests(context, root, allowed_origin, blocked, missing)
        page = context.new_page()
        if args.command == "shot":
            paths = []
            pages = []
            for state, url in urls:
                captures, entries = shot(page, url, state, args, output)
                paths.extend(captures)
                pages.extend(entries)
            data = {"screenshots": [path.name for path in paths], "pages": pages}
            kind = "full-page"
            if args.clip:
                kind = "element"
            elif args.fold:
                kind = "viewport"
            summary = f"Captured {len(paths)} {kind} screenshots."
        else:
            preparation = ready(page, urls[0][1], args)
            if args.command == "audit":
                data, paths, summary = audit(page, tokens, output)
            elif args.command == "frames":
                data, paths, summary = frames(page, context, args, output)
            else:
                data, paths, summary = tab_order(page, context, args, output)
            data.update(preparation)
    except (Error, ValueError) as error:
        data, paths, summary = {"error": str(error)}, [], f"Error: {error}"
    finally:
        context.close()
    for url, reason, tunnel in denials[first_denial:]:
        urls = network_urls.get(origin(url)[1:]) if tunnel else None
        for blocked_url in sorted(urls or {url}):
            blocked.append({"url": blocked_url, "reason": reason})
    data["blocked_requests"] = blocked
    missing = sorted(set(missing))
    data["missing_files"] = missing
    report = output / f"{args.command}.json"
    report.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(summary)
    print(f"Blocked requests: {len(blocked)}")
    for request in blocked:
        print(f"  {request['url']} — {request['reason']}")
    print(f"Missing files: {len(missing)}")
    for url in missing:
        print(f"  {url}")
    for path in [report, *paths]:
        print(path)
    return 1 if "error" in data else 0


def run(args, url, root, allowed_origin, tokens):
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    urls = [(state, state_url(url, state)) for state in args.states] if args.states else [(None, url)]
    with network_proxy(allowed_origin, tunnel_http=args.command == "image") as (proxy, denials), sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            chromium_sandbox=True,
            proxy={"server": proxy, "bypass": "<-loopback>"},
            args=["--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
        )
        try:
            if args.command == "image":
                return save_image(playwright, browser, args, proxy, denials, output)
            if args.command == "walkthrough":
                return walkthrough(browser, args, url, root, denials, output)
            if args.command == "shot":
                return capture(browser, args, urls, root, allowed_origin, tokens, output, denials)
            status = 0
            for state, state_target in urls:
                directory = output / state if state is not None else output
                directory.mkdir(parents=True, exist_ok=True)
                status |= capture(browser, args, [(state, state_target)], root, allowed_origin, tokens, directory, denials)
            return status
        finally:
            browser.close()


IMAGE_TYPES = {
    "image/png": (".png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/jpeg": (".jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/webp": (".webp", lambda data: data[:4] == b"RIFF" and data[8:12] == b"WEBP"),
    "image/gif": (".gif", lambda data: data[:6] in {b"GIF87a", b"GIF89a"}),
}


def save_image(playwright, browser, args, proxy, denials, output):
    request = playwright.request.new_context(proxy={"server": proxy})
    first_denial = len(denials)
    try:
        target_url = args.url
        deadline = time.monotonic() + args.load_timeout
        for _ in range(21):
            # HTTP image requests use CONNECT too, so check the full origin before
            # following a redirect, including a change of scheme on the same port.
            if urlsplit(target_url).scheme not in {"http", "https"}:
                raise ValueError("image redirects accept only http and https")
            network_addresses(origin(target_url), origin(args.url))
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ValueError(f"image did not load in {args.load_timeout} s")
            response = request.get(target_url, timeout=remaining * 1000, max_redirects=0)
            if response.status not in {301, 302, 303, 307, 308}:
                break
            location = response.headers.get("location")
            if not location:
                break
            target_url = urljoin(target_url, location)
            response.dispose()
        else:
            raise ValueError("image exceeded 20 redirects")
        if denials[first_denial:]:
            raise ValueError(denials[first_denial][1])
        if response.status != 200:
            raise ValueError(f"the site answered {response.status}; expected 200")
        content_type = response.headers.get("content-type", "missing Content-Type").split(";")[0].strip().lower()
        if content_type not in IMAGE_TYPES:
            raise ValueError(f"got {content_type}, not an image; the site may have shown a bot check")
        limit = 25 * 1024 * 1024
        length = response.headers.get("content-length")
        if length is not None and int(length) > limit:
            raise ValueError("image exceeds 25 MB (Content-Length)")
        data = response.body()
        if len(data) > limit:
            raise ValueError("image exceeds 25 MB")
        extension, matches = IMAGE_TYPES[content_type]
        if not matches(data):
            raise ValueError(f"file signature does not match {content_type}")
        page = browser.new_page()
        try:
            encoded = base64.b64encode(data).decode("ascii")
            size = page.evaluate("""async source => {
                const image = new Image();
                image.src = source;
                await image.decode();
                return {width: image.naturalWidth, height: image.naturalHeight};
            }""", f"data:{content_type};base64,{encoded}")
        finally:
            page.close()
        stem = args.name if args.name is not None else Path(urlsplit(args.url).path).stem
        stem = re.sub(r"[^A-Za-z0-9._-]", "", stem)[:80].strip(".") or "image"
        # Exclusive creation also protects against another download choosing the same name.
        index = 1
        while True:
            suffix = f"-{index}" if index > 1 else ""
            path = output / f"{stem}{suffix}{extension}"
            try:
                with path.open("xb") as target:
                    target.write(data)
                break
            except FileExistsError:
                index += 1
        report = {"image": path.name, "source": args.url, "final_url": response.url,
                  "type": content_type, "bytes": len(data), **size}
        status = 0
    except (Error, OSError, ValueError) as error:
        report = {"error": str(error)}
        status = 1
        print(f"Error: {error}")
    finally:
        request.dispose()
    report_path = output / "image.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(report_path)
    if not status:
        print(path)
    return status


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def widths(value):
    return list(dict.fromkeys(positive_int(width) for width in value.split(",")))


def state_names(names, kind="state"):
    for name in names:
        if not isinstance(name, str):
            raise ValueError(f"{kind} name {name!r} must be text")
        stem = name.partition(".")[0].rstrip()
        reserved = re.fullmatch(r"CON|CONIN\$|CONOUT\$|PRN|AUX|NUL|(?:COM|LPT)[0-9¹²³]", stem, re.IGNORECASE)
        if not name or name.endswith(".") or re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or reserved:
            raise ValueError(f"{kind} name {name!r} must be usable as a file or folder name")
    if len({name.casefold() for name in names}) != len(names):
        raise ValueError(f"{kind} names must be distinct regardless of case")
    return names


def states(value):
    try:
        return state_names(list(dict.fromkeys(name.strip() for name in value.split(","))))
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


WALKTHROUGH_HELP = """Walk a prototype through the plan beside it. The plan is JSON:

  {
    "page": "prototype.html",
    "widths": [1440, 390],
    "states": {"empty": "No orders yet", "row-menu": "The menu open on a paid order"},
    "motion": [
      {"name": "open-filters", "state": "empty", "action": "click", "selector": "#filters"}
    ]
  }

"page" is relative to the plan, and everything it loads must sit in the plan's folder.
"widths" defaults to 1440 and 390. "states" maps each ?state= name to what it shows; the
page with no state is captured too. Each "motion" entry is one row of the motion plan that
a user starts: the action (click, hover, or focus) on the selector, in the named state or
the page with no state, captured as a frame strip at every width.

Captures go to OUT/states/ and OUT/motion/<name>/<width>/."""


def load_plan(path):
    plan = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(plan, dict) or not isinstance(plan.get("page"), str) or not plan["page"]:
        raise ValueError('the plan needs "page": the prototype file, relative to the plan')
    sizes = plan.get("widths", [1440, 390])
    if not isinstance(sizes, list) or not sizes or any(type(width) is not int or width < 1 for width in sizes):
        raise ValueError('"widths" must be a list of positive whole numbers')
    shown = plan.get("states", {})
    if not isinstance(shown, dict) or any(not isinstance(text, str) for text in shown.values()):
        raise ValueError('"states" must map each state name to what it shows')
    motion = plan.get("motion", [])
    if not isinstance(motion, list) or any(not isinstance(entry, dict) for entry in motion):
        raise ValueError('"motion" must be a list of entries')
    state_names([entry.get("name") for entry in motion], "motion")
    for entry in motion:
        name = entry["name"]
        if entry.get("action") not in {"click", "hover", "focus"}:
            raise ValueError(f'motion {name!r}: "action" must be click, hover, or focus')
        if not isinstance(entry.get("selector"), str) or not entry["selector"]:
            raise ValueError(f'motion {name!r} needs a "selector"')
        if entry.get("state") is not None and entry["state"] not in shown:
            raise ValueError(f'motion {name!r}: state {entry["state"]!r} is not in "states"')
    return {"page": plan["page"], "widths": list(dict.fromkeys(sizes)),
            "states": state_names(list(shown)), "motion": motion}


def walkthrough(browser, args, url, root, denials, output):
    plan = args.plan_data
    shared = {"url": None, "load_timeout": args.load_timeout, "keep_banners": args.keep_banners,
              "color_scheme": args.color_scheme, "reduced_motion": args.reduced_motion}
    folder = output / "states"
    folder.mkdir(parents=True, exist_ok=True)
    shot_args = argparse.Namespace(command="shot", width=plan["widths"][0], widths=plan["widths"],
                                   viewport_height=900, clip=None, fold=False, **shared)
    targets = [(None, url)] + [(state, state_url(url, state)) for state in plan["states"]]
    status = capture(browser, shot_args, targets, root, None, {}, folder, denials)
    reports = [("states", folder / "shot.json")]
    for entry in plan["motion"]:
        state = entry.get("state")
        for width in plan["widths"]:
            folder = output / "motion" / entry["name"] / str(width)
            folder.mkdir(parents=True, exist_ok=True)
            frame_args = argparse.Namespace(command="frames", width=width, action=entry["action"],
                                            selector=entry["selector"], clip=None, frames=6, **shared)
            target = state_url(url, state) if state is not None else url
            status |= capture(browser, frame_args, [(state, target)], root, None, {}, folder, denials)
            reports.append((f"{entry['name']} at {width}", folder / "frames.json"))
    blocked, missing, still, failed = 0, 0, [], []
    for label, report in reports:
        data = json.loads(report.read_text(encoding="utf-8"))
        blocked += len(data["blocked_requests"])
        missing += len(data["missing_files"])
        if "error" in data:
            failed.append(f"{label}: {data['error'].splitlines()[0]}")
        elif report.name == "frames.json" and not data["animations"]:
            # A wrong selector or a motion the page never built both show up here.
            still.append(label)
    print(f"Walkthrough: {1 + len(plan['states'])} states at {', '.join(map(str, plan['widths']))}, "
          f"{len(plan['motion'])} motion entries.")
    print(f"Total blocked requests: {blocked}")
    print(f"Total missing files: {missing}")
    print(f"Motion with no animation: {len(still)}")
    for label in still:
        print(f"  {label}")
    print(f"Failed: {len(failed)}")
    for line in failed:
        print(f"  {line}")
    return status


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    shot = commands.add_parser("shot", help="capture page, viewport, or element PNG screenshots")
    audit_parser = commands.add_parser("audit", help="list distinct visual values and how often they occur")
    frames_parser = commands.add_parser("frames", help="sample the animations after an interaction")
    tab_parser = commands.add_parser("tab-order", help="record keyboard focus order and indicators")
    walk_parser = commands.add_parser(
        "walkthrough", help="capture every state a plan names at each width, and a frame strip for each motion",
        description=WALKTHROUGH_HELP, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    walk_parser.add_argument("--plan", type=Path, required=True, help="the plan, such as walkthrough.json beside the prototype")
    walk_parser.add_argument("--out", type=Path, required=True, help="directory to write captures into")
    walk_parser.add_argument("--color-scheme", choices=["light", "dark"], default="light")
    walk_parser.add_argument("--reduced-motion", action="store_true")
    # A plan's page is always a local file, so the options for web pages do not apply.
    walk_parser.set_defaults(url=None, file=None, root=None, states=None, load_timeout=20, keep_banners=False)
    image_parser = commands.add_parser("image", help="download a hosted PNG, JPEG, WebP or GIF through the network proxy")
    image_parser.add_argument("--url", required=True, help="http(s) image URL")
    image_parser.add_argument("--out", type=Path, required=True)
    image_parser.add_argument("--name", help="output filename stem (default: URL filename)")
    image_parser.set_defaults(root=None, states=None)
    for command in [shot, audit_parser, frames_parser, tab_parser, image_parser]:
        command.add_argument("--load-timeout", type=positive_int, default=20, metavar="SECONDS",
                             help="URL load timeout in seconds (default: 20)")
        command.add_argument("--keep-banners", action="store_true", help="keep URL consent banners visible")
    for command in [shot, audit_parser, frames_parser, tab_parser]:
        source = command.add_mutually_exclusive_group(required=True)
        source.add_argument("--url")
        source.add_argument("--file", type=Path)
        command.add_argument("--root", type=Path, help="allowed file root (default: input file's folder)")
        command.add_argument("--out", type=Path, required=True, help="directory to write captures into")
        command.add_argument("--width", type=positive_int, default=1440)
        command.add_argument("--color-scheme", choices=["light", "dark"], default="light")
        command.add_argument("--reduced-motion", action="store_true")
        command.add_argument(
            "--states",
            type=states,
            help="comma-separated names to load via ?state=NAME. Only named states are captured. "
            "For the default page, make a separate call without --states or include a name for it.",
        )
    shot.add_argument("--widths", type=widths, help="comma-separated widths (default: 1440,390)")
    shot.add_argument("--clip", metavar="CSS", help="capture the box of one matching element")
    shot.add_argument("--viewport-height", type=positive_int, default=900, help="viewport height (default: 900)")
    shot.add_argument("--fold", action="store_true", help="capture only the viewport")
    audit_parser.add_argument("--tokens", type=Path)
    frames_parser.add_argument("--action", choices=["click", "hover", "focus"], required=True)
    frames_parser.add_argument("--selector", required=True)
    frames_parser.add_argument("--clip")
    frames_parser.add_argument("--frames", type=positive_int, default=6)
    tab_parser.add_argument("--max", type=positive_int, default=40, help="maximum Tab presses (default: 40)")
    args = parser.parse_args()
    if args.url is not None and args.root is not None:
        parser.error("--root requires --file")
    if args.command == "frames" and args.frames < 2:
        parser.error("--frames must be at least 2 to capture both endpoints")
    if args.command == "shot" and args.widths is None:
        args.widths = [args.width, 390] if args.width != 390 else [390]
    return parser, args


def main():
    parser, args = parse_args()
    root = None
    allowed_origin = None
    tokens = {}
    try:
        if args.command == "walkthrough":
            args.plan_data = load_plan(args.plan)
            args.file = args.plan.parent / args.plan_data["page"]
            args.root = args.plan.parent
        if args.url is not None:
            if urlsplit(args.url).scheme not in {"http", "https"}:
                raise ValueError("--url accepts only http and https")
            url = args.url
            allowed_origin = origin(url)
        else:
            root = (args.root if args.root is not None else args.file.absolute().parent).resolve(strict=True)
            if not root.is_dir():
                raise ValueError(f"--root is not a directory: {root}")
            path = args.file.resolve(strict=True)
            url = path.as_uri()
            if not file_path(url).is_relative_to(root):
                raise ValueError(f"--file resolves outside --root: {path}")
            if not path.is_file():
                raise ValueError(f"--file is not a file: {path}")
        if args.command == "audit" and args.tokens:
            tokens = json.loads(args.tokens.read_text(encoding="utf-8"))
            if not isinstance(tokens, dict) or any(
                key not in TOKEN_GROUPS.values() or not isinstance(values, list)
                or any(not isinstance(value, (str, int, float)) or isinstance(value, bool) for value in values)
                for key, values in tokens.items()
            ):
                raise ValueError("--tokens must be an object with supported token groups and lists of allowed values")
            tokens = {key: [str(value) for value in values] for key, values in tokens.items()}
        return run(args, url, root, allowed_origin, tokens)
    except (Error, OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
