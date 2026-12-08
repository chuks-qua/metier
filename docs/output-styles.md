# Output styles

The plugin ships the [Straight](../output-styles/straight.md) output style for
Claude Code. Codex has no output styles.

## The reminder hook

Over a long chat, replies drift away from a style. The plugin's hook repeats a
style's core rule beside your message: on a chat's first message, and after a
reply runs long. It is a small Go program, built for Windows, macOS and Linux
from `hooks/src`.

Only the plugin brings the hook. Copying `output-styles/straight.md` into
`~/.claude/output-styles/` gives you the style without it.

## Using the hook in your own style

Add these lines to the style's frontmatter:

- `nudge:` the reminder text.
- `nudge-after-words:` optional. A reply longer than this many words counts as long, so the next message gets the reminder too.
