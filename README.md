# metier

Agent skills that replace the agent's generic first attempt at a task with
work a developer or designer can pick up and use.

| Skill | Say | What it does |
| --- | --- | --- |
| [craft](skills/craft/README.md) | `/craft` | Builds finished UI designs side by side on one canvas, then builds the one you pick. |

## Install

As a Claude Code plugin:

```text
/plugin marketplace add chuks-qua/metier
/plugin install metier@metier
```

Or with the skills CLI, for Claude Code or Codex:

```sh
npx skills add chuks-qua/metier
```

craft also needs Playwright: see its [setup](skills/craft/README.md#setup).

## Output style

The plugin adds [Straight](output-styles/straight.md), a Claude Code output
style that says what changed or gives the answer, then stops. Turn it on in
your Claude Code settings:

```json
{ "outputStyle": "metier:Straight" }
```

## More

- [Writing your own output style](docs/output-styles.md)
- [Making a skill](docs/making-a-skill.md)

## License

[MIT](LICENSE).
