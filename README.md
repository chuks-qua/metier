# metier

My stack of agent skills. Each one replaces the agent's generic first attempt
at a task with work a developer or designer can pick up and use.
The name comes from the French word métier: the trade a person is best at.

| Skill | Say | What it does |
| --- | --- | --- |
| [craft](skills/craft/SKILL.md) | `/craft` | Gathers real reference pictures, builds three finished designs you pick between on one canvas, then builds the one you pick or packages it for someone else to build. It only runs when you type it. Needs Playwright: see its [setup](skills/craft/README.md#setup). |

## Output style

[Straight](output-styles/straight.md) makes Claude Code talk like a busy
senior colleague. It says what changed, or gives the answer and the reason
that decides it, then stops. It leaves out its process, recaps, and advice you
did not ask for.

Turn it on with `"outputStyle": "metier:Straight"` in your Claude Code
settings. Over a long chat, replies drift away from a style, so the plugin
also adds a hook that repeats the style's core rule beside your message: on a
chat's first message, and after a reply runs long. The hook is a small program
built for Windows, macOS, and Linux from the Go source in `hooks/src`.
Codex has no output styles.

Your own styles can use the hook too. Put the reminder text in a `nudge:` line
in the style's frontmatter. To also remind after a long reply, add
`nudge-after-words:` with the length that counts as long.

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

Only the plugin brings the output style's hook. Without it, copy
`output-styles/straight.md` into `~/.claude/output-styles/` and select it as
`Straight`.

## Make them yours

craft names the models it was tuned with: Claude Sonnet builders, and GPT-6.1
Sol and Terra for reference scouts and the click-through critic through T3
Code's delegate tool. Each falls back to Claude. Change them in the skill,
or put your own choices in your `CLAUDE.md` or `AGENTS.md`.

To add your own skill, read [making a skill](docs/making-a-skill.md).

## License

[MIT](LICENSE).
