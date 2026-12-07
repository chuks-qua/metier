# Contributing

## Checks to run

Run these from the repository root before each commit:

```sh
python scripts/verify.py
python -m unittest discover -s tests
```

The verifier must end with `All checks passed`. Every test must pass.

After changing `hooks/src`, run `python scripts/build_hooks.py` (needs Go
1.27.4) and commit `hooks/bin` with the change. `scripts/verify.py` fails until
you rebuild the programs.

## Add or change a skill

1. Create or edit `skills/<name>/SKILL.md`. Use a kebab-case folder name.
2. Set frontmatter `name` to the folder name. Write a `description` that says when to use the skill.
3. Keep reference material in files beside `SKILL.md`, reached by relative links.
4. For a skill only the user starts, set `disable-model-invocation: true`. For Codex, add `agents/openai.yaml` with `policy: allow_implicit_invocation: false`, using a nested YAML mapping as craft does.
5. Put tests for the skill's scripts in `tests/<name>/`, with an empty `__init__.py` so `unittest` finds them. Tests for the whole repository stay in `tests/`.
6. Add a row to the skills table in [README.md](README.md).
7. Test it on an unseen brief with a fresh agent, as step 5 of [making a skill](docs/making-a-skill.md) says.

## Commits and pull request titles

Use [Conventional Commits](https://www.conventionalcommits.org/), such as
`feat: add a skill` or `fix(craft): correct a canvas link`. The squash-merge
title becomes the commit on `main`. release-please reads it to build the
changelog and choose the version.

## Merge policy

`main` is the default and release branch. Push straight to `main` or
squash-merge a pull request. Either way, the commit title follows Conventional
Commits. Keep each commit to one logical change.

## Releases

Follow [the release guide](docs/operations/release.md).

## Privacy

This repository is public. Do not commit personal names, company names, private
data, secrets or local file paths. Use `chuks-qua` in author and owner fields.
Email addresses must use GitHub noreply addresses or the example domains.
Keep personal words in an untracked `.private-words` file, one per line.
The verifier checks them without printing them. Blank lines and lines starting
with `#` are ignored.
