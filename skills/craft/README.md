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

## Models

craft names the models it was tuned with: Claude Sonnet builders, and GPT-6.1
Sol and Terra for reference scouts and the click-through critic through T3
Code's delegate tool. Each falls back to Claude. Change them in
[SKILL.md](SKILL.md), or put your own choices in your `CLAUDE.md` or
`AGENTS.md`.
