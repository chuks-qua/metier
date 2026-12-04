# metier

My stack of agent skills. Each one replaces the agent's generic first attempt
at a task with work a developer or designer can pick up and use.
The name comes from the French word métier: the trade a person is best at.

| Skill | Say | What it does |
| --- | --- | --- |
| [craft](skills/craft/SKILL.md) | `/craft` | Gathers real reference pictures, builds three finished designs you pick between on one canvas, then builds the one you pick or packages it for someone else to build. It only runs when you type it. Needs Playwright: see its [setup](skills/craft/README.md#setup). |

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

## Make them yours

craft names the models it was tuned with: Claude Sonnet builders, and GPT-6.1
Sol and Terra for reference scouts and the click-through critic through T3
Code's delegate tool. Each falls back to Claude. Change them in the skill,
or put your own choices in your `CLAUDE.md` or `AGENTS.md`.

To add your own skill, read [making a skill](docs/making-a-skill.md).

## License

[MIT](LICENSE).
