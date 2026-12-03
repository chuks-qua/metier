# craft

craft designs product UI. Type `/craft` with the screen, flow or change to
design. [SKILL.md](SKILL.md) is what the agent follows.

## Setup

craft looks at its own work in a real browser. Its scripts take screenshots of
each design at desktop and phone widths, save pictures of the reference sites
it learns from, and check spacing, colours and tab order on the page. They need
Python 3.11 or later and Playwright with Chromium:

```sh
python -m pip install playwright
python -m playwright install chromium
```

craft opens web pages in Chromium with its security sandbox on. Ubuntu 23.10
and later block that sandbox by default. If craft reports "No usable sandbox",
follow [Chromium's guide to this Ubuntu rule](https://chromium.googlesource.com/chromium/src/+/main/docs/security/apparmor-userns-restrictions.md)
rather than turning the sandbox off.
