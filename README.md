# metier

My stack of agent skills. Each one replaces the agent's generic first attempt
at a task with work a developer or designer can pick up and use.
The name comes from the French word métier: the trade a person is best at.

| Skill | Say | What it does |
| --- | --- | --- |
| [craft](skills/craft/SKILL.md) | `/craft` | Gathers real reference pictures, builds three finished designs you pick between on one canvas, then builds the one you pick. It only runs when you type it. |

## Install

Choose one of these ways.

As a Claude Code plugin:

```text
/plugin marketplace add chuks-qua/metier
/plugin install metier@metier
```

With the skills CLI:

```sh
npx skills add chuks-qua/metier
```

Or copy `skills/*` into `~/.claude/skills/` for Claude Code and
`~/.agents/skills/` for Codex.

## Requirements

craft's scripts need Python 3.11 or later and Playwright with Chromium:

```sh
python -m pip install playwright
python -m playwright install chromium
```

craft opens web pages in Chromium with its security sandbox on. Ubuntu 23.10
and later block that sandbox by default. If craft reports "No usable sandbox",
follow [Chromium's guide to this Ubuntu rule](https://chromium.googlesource.com/chromium/src/+/main/docs/security/apparmor-userns-restrictions.md)
rather than turning the sandbox off.

## Make them yours

craft names the models it was tuned with: Claude Sonnet builders, and GPT-6.1
Sol and Terra for reference scouts and the click-through critic through T3
Code's delegate tool. Each falls back to Claude. Change them in the skill,
or put your own choices in your `CLAUDE.md` or `AGENTS.md`.

To add your own skill, read [making a skill](docs/making-a-skill.md).

## License

[MIT](LICENSE).
