# Working in metier

metier is a personal stack of agent skills. Each one replaces the agent's
generic first attempt at a task with work a developer or designer can pick up
and use.

Each skill has a self-contained folder under `skills/`. A skill's tests live in
`tests/<skill>/`, beside an empty `__init__.py`; tests for the whole repository
stay in `tests/` itself.
Output styles live in `output-styles/`. The plugin's hooks live in `hooks/`,
registered in `hooks/hooks.json`, and their tests sit in `tests/` itself.
After changing `hooks/src`, run `python scripts/build_hooks.py` (needs Go
1.27.4) and commit `hooks/bin` with the change. `scripts/verify.py` fails until
you rebuild the programs.
`scripts/verify.py` checks the repository. Guides live in `docs/`.

Before every commit, run both checks from the repository root:

```sh
python scripts/verify.py
python -m unittest discover -s tests
```

This is a public repository. Keep personal names, company names, private data,
secrets and local file paths out of tracked files. Use `chuks-qua` for author
and owner fields. Keep personal words in an untracked `.private-words` file,
one per line, so `scripts/verify.py` catches them without printing them.

Use Conventional Commits, with one logical change per commit. release-please
builds the changelog and version from commit titles.

To add a skill, start with [making a skill](docs/making-a-skill.md) and
[contribution rules](CONTRIBUTING.md).
